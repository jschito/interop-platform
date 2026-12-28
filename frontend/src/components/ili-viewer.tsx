/**
 * Read-only view of the two models of a transformation set-up: one at a time, or
 * side by side to see which parts correspond. The files are the set-up's own copies
 * (`/transform/setups/{id}/files/source.ili|target.ili`) — no new way to reach a file.
 *
 * Highlighting is deliberately light: keywords, comments, strings and numbers, done
 * with one regular expression per line. Clicking a name marks it in both models.
 */
import { Box, Button, Group, Loader, Modal, ScrollArea, SegmentedControl, SimpleGrid, Text } from '@mantine/core'
import { IconFileCode } from '@tabler/icons-react'
import { useQuery } from '@tanstack/react-query'
import { Fragment, useMemo, useState } from 'react'

import { api } from '../lib/api'

export type ViewerMessages = {
  open: string
  title: string
  source: string
  target: string
  both: string
  loading: string
  failed: string
  hint: string
}

const KEYWORDS = new Set(
  (
    'ABSTRACT AGGREGATES AGGREGATION ALL AND ANY ANYCLASS ANYSTRUCTURE ARCS AREA AS ASSOCIATION AT ' +
    'ATTRIBUTE ATTRIBUTES BAG BASE BASED BASKET BINARY BLACKBOX BOOLEAN BY CIRCULAR CLASS CLOCKWISE ' +
    'CONSTRAINT CONSTRAINTS CONTEXT CONTINUOUS CONTRACTED COORD COUNTERCLOCKWISE DATE DATETIME DEFINED ' +
    'DEPENDS DERIVED DIRECTED DOMAIN END ENUMTREEVAL ENUMVAL EQUAL EXISTENCE EXTENDED EXTENDS EXTERNAL ' +
    'FINAL FIRST FORM FORMAT FROM FUNCTION GENERIC GENERICS GRAPHIC HALIGNMENT HIDING IMPORTS IN ' +
    'INHERITANCE INSPECTION INTERLIS JOIN LAST LINE LIST LNBASE LOCAL MANDATORY METAOBJECT MODEL MTEXT ' +
    'MULTIAREA MULTICOORD MULTIPOLYLINE MULTISURFACE NAME NO NOT NULL NUMERIC OBJECT OBJECTS OF OID ON OR ' +
    'ORDERED OTHERS OVERLAPS PARAMETER PARENT PI POLYLINE PROJECTION REFERENCE REFSYSTEM REQUIRED ' +
    'RESTRICTION ROTATION SET SIGN STRAIGHTS STRUCTURE SUBDIVISION SURFACE SYMBOLOGY TEXT THATAREA THIS ' +
    'THISAREA TIME TO TOPIC TRANSIENT TRANSLATION TYPE UNDEFINED UNION UNIQUE UNIT UNQUALIFIED URI ' +
    'VALIGNMENT VERSION VERTEX VIEW WHEN WHERE WITH WITHOUT XMLNS'
  ).split(' '),
)

// one token per match: a comment, a string, a word, a number, or anything else
const TOKEN = /(!!.*$)|(\/\*.*?(?:\*\/|$))|("(?:[^"\\]|\\.)*"?)|([A-Za-z_][A-Za-z0-9_]*)|(\d+(?:\.\d+)?)|(\s+|.)/g

function decode(buffer: ArrayBuffer): string {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(buffer)
  } catch {
    return new TextDecoder('iso-8859-1').decode(buffer)
  }
}

type Token = { kind: 'comment' | 'string' | 'keyword' | 'name' | 'number' | 'plain'; text: string }

/** Lines of tokens. A block comment may span lines, so the state is carried along. */
function tokenize(text: string): Token[][] {
  const out: Token[][] = []
  let inBlock = false
  for (const line of text.replace(/\r\n?/g, '\n').split('\n')) {
    const tokens: Token[] = []
    let rest = line
    if (inBlock) {
      const end = rest.indexOf('*/')
      tokens.push({ kind: 'comment', text: end < 0 ? rest : rest.slice(0, end + 2) })
      rest = end < 0 ? '' : rest.slice(end + 2)
      inBlock = end < 0
    }
    for (const m of rest.matchAll(TOKEN)) {
      const [all, lineComment, block, str, word, num] = m
      if (lineComment || block) {
        if (block && !block.endsWith('*/')) inBlock = true
        tokens.push({ kind: 'comment', text: all })
      } else if (str) tokens.push({ kind: 'string', text: all })
      else if (word) tokens.push({ kind: KEYWORDS.has(word) ? 'keyword' : 'name', text: all })
      else if (num) tokens.push({ kind: 'number', text: all })
      else tokens.push({ kind: 'plain', text: all })
    }
    out.push(tokens)
  }
  return out
}

const COLOR: Partial<Record<Token['kind'], string>> = {
  comment: 'var(--mantine-color-green-8)',
  string: 'var(--mantine-color-orange-8)',
  keyword: 'var(--mantine-color-blue-8)',
  number: 'var(--mantine-color-grape-8)',
}

function IliText({ text, marked, onMark }: { text: string; marked: string | null; onMark: (w: string) => void }) {
  const lines = useMemo(() => tokenize(text), [text])
  return (
    <Box component="pre" m={0} fz={12} lh={1.45} style={{ fontFamily: 'var(--mantine-font-family-monospace)' }}>
      {lines.map((tokens, index) => (
        <div key={index}>
          <span style={{ display: 'inline-block', width: '3.2em', color: 'var(--mantine-color-dimmed)', userSelect: 'none' }}>
            {index + 1}
          </span>
          {tokens.map((tok, k) =>
            tok.kind === 'plain' ? (
              <Fragment key={k}>{tok.text}</Fragment>
            ) : (
              <span
                key={k}
                onClick={tok.kind === 'name' ? () => onMark(tok.text) : undefined}
                style={{
                  color: COLOR[tok.kind],
                  fontWeight: tok.kind === 'keyword' ? 600 : undefined,
                  cursor: tok.kind === 'name' ? 'pointer' : undefined,
                  background: tok.kind === 'name' && marked === tok.text ? 'var(--mantine-color-yellow-3)' : undefined,
                }}
              >
                {tok.text}
              </span>
            ),
          )}
        </div>
      ))}
    </Box>
  )
}

function useModelText(setupId: string, name: 'source.ili' | 'target.ili', enabled: boolean) {
  return useQuery({
    queryKey: ['setup-model', setupId, name],
    enabled,
    staleTime: Infinity,
    queryFn: async () =>
      decode((await api.get<ArrayBuffer>(`/transform/setups/${setupId}/files/${name}`, { responseType: 'arraybuffer' })).data),
  })
}

function Pane({ title, text, loading, failed, marked, onMark, t }: {
  title: string; text?: string; loading: boolean; failed: boolean
  marked: string | null; onMark: (w: string) => void; t: ViewerMessages
}) {
  return (
    <Box style={{ minWidth: 0 }}>
      <Text fw={600} size="sm" mb={4}>
        {title}
      </Text>
      <ScrollArea h="70vh" type="auto" style={{ border: '1px solid var(--mantine-color-default-border)', borderRadius: 4 }}>
        <Box p="xs">
          {loading ? (
            <Group gap="xs">
              <Loader size="xs" />
              <Text size="sm">{t.loading}</Text>
            </Group>
          ) : failed || text === undefined ? (
            <Text size="sm" c="red">{t.failed}</Text>
          ) : (
            <IliText text={text} marked={marked} onMark={onMark} />
          )}
        </Box>
      </ScrollArea>
    </Box>
  )
}

/** A button that opens both models of a set-up, one at a time or side by side. */
export function ModelViewer({ setupId, sourceName, targetName, t, size = 'sm' }: {
  setupId: string; sourceName: string; targetName: string; t: ViewerMessages; size?: 'xs' | 'sm'
}) {
  const [opened, setOpened] = useState(false)
  const [view, setView] = useState<'source' | 'target' | 'both'>('both')
  const [marked, setMarked] = useState<string | null>(null)
  const source = useModelText(setupId, 'source.ili', opened)
  const target = useModelText(setupId, 'target.ili', opened)
  const mark = (word: string) => setMarked((current) => (current === word ? null : word))
  const pane = (side: 'source' | 'target') => {
    const q = side === 'source' ? source : target
    return (
      <Pane
        key={side}
        title={side === 'source' ? `${t.source}: ${sourceName}` : `${t.target}: ${targetName}`}
        text={q.data}
        loading={q.isLoading}
        failed={q.isError}
        marked={marked}
        onMark={mark}
        t={t}
      />
    )
  }
  return (
    <>
      <Button variant="default" size={size} leftSection={<IconFileCode size={16} />} onClick={() => setOpened(true)}>
        {t.open}
      </Button>
      <Modal opened={opened} onClose={() => setOpened(false)} title={t.title} size="95%">
        <Group justify="space-between" mb="sm">
          <SegmentedControl
            value={view}
            onChange={(v) => setView(v as typeof view)}
            data={[
              { value: 'source', label: t.source },
              { value: 'target', label: t.target },
              { value: 'both', label: t.both },
            ]}
          />
          <Text size="xs" c="dimmed">{t.hint}</Text>
        </Group>
        {view === 'both' ? (
          <SimpleGrid cols={{ base: 1, md: 2 }}>{[pane('source'), pane('target')]}</SimpleGrid>
        ) : (
          pane(view)
        )}
      </Modal>
    </>
  )
}
