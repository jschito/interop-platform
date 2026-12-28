import {
  Accordion,
  Anchor,
  Badge,
  Box,
  Button,
  Code,
  CopyButton,
  Group,
  List,
  Loader,
  SegmentedControl,
  Stack,
  Table,
  Text,
} from '@mantine/core'
import { useDebouncedValue } from '@mantine/hooks'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { localDe, type LocalMessages } from '../i18n/local.de'
import { localEn } from '../i18n/local.en'
import { api } from '../lib/api'
import {
  renderCommand,
  type LocalCommandData,
  type LocalCommandPart,
  type Shell,
} from '../lib/local-command'
import { useI18n } from '../state/language-context'

function useLocalTexts(): LocalMessages {
  const { lang } = useI18n()
  return lang === 'en' ? localEn : localDe
}

// Most participants sit at a Windows machine; the others know to switch.
function defaultShell(): Shell {
  return typeof navigator !== 'undefined' && /Win/i.test(navigator.platform) ? 'powershell' : 'bash'
}

/**
 * "The same without the platform": the command a service stands for, ready to
 * copy, with every argument explained and — set apart — what the platform adds
 * for its own protection.
 *
 * The services are front ends over open-source command-line tools. Showing the
 * command is what makes them transferable: a participant can do after the course,
 * on their own machine, what the button did here. The same idea as the request
 * builder on the OGC page, where the URL stays visible while the form is filled in.
 */
export function LocalCommandView({ data }: { data: LocalCommandData }) {
  const tx = useLocalTexts()
  const [shell, setShell] = useState<Shell>(defaultShell)
  const command = renderCommand(data.parts, shell)

  return (
    <Stack gap="sm">
      <Group gap="xs">
        <Text fw={600}>{tx.title}</Text>
        <Badge variant="light" color="gray">
          {data.tool.name} · {data.tool.version}
        </Badge>
      </Group>
      <Text size="sm" c="dimmed">
        {tx.intro(data.tool.name, data.tool.version)}
      </Text>

      <Group justify="space-between" gap="xs">
        <SegmentedControl
          size="xs"
          value={shell}
          onChange={(v) => setShell(v as Shell)}
          data={[
            { value: 'powershell', label: tx.shellPowerShell },
            { value: 'bash', label: tx.shellBash },
          ]}
        />
        <CopyButton value={command}>
          {({ copied, copy }) => (
            <Button size="xs" variant="default" onClick={copy}>
              {copied ? tx.copied : tx.copy}
            </Button>
          )}
        </CopyButton>
      </Group>

      <Box
        style={{
          overflow: 'auto',
          background: 'var(--mantine-color-dark-8)',
          borderRadius: 6,
        }}
        p="sm"
      >
        <Code block style={{ background: 'transparent', color: 'var(--mantine-color-gray-3)' }}>
          {command}
        </Code>
      </Box>

      {data.placeholders.length > 0 && (
        <Box>
          <Text size="sm" fw={600}>
            {tx.replaceTitle}
          </Text>
          <List size="sm" spacing={2}>
            {data.placeholders.map((p) => (
              <List.Item key={p}>
                <Code>{p}</Code> — {tx.placeholders[p] ?? ''}
              </List.Item>
            ))}
          </List>
        </Box>
      )}

      <Accordion variant="separated" multiple>
        <Accordion.Item value="explain">
          <Accordion.Control>{tx.explainTitle}</Accordion.Control>
          <Accordion.Panel>
            <PartsTable parts={data.parts} tx={tx} />
          </Accordion.Panel>
        </Accordion.Item>

        {data.platform_parts.length > 0 && (
          <Accordion.Item value="platform">
            <Accordion.Control>{tx.platformTitle}</Accordion.Control>
            <Accordion.Panel>
              <Stack gap="xs">
                <Text size="sm">{tx.platformIntro}</Text>
                <PartsTable parts={data.platform_parts} tx={tx} />
              </Stack>
            </Accordion.Panel>
          </Accordion.Item>
        )}

        <Accordion.Item value="other">
          <Accordion.Control>{tx.otherWaysTitle}</Accordion.Control>
          <Accordion.Panel>
            <Stack gap="xs">
              <List size="sm" spacing="xs">
                {(tx.otherWays[data.tool.name] ?? []).map((way) => (
                  <List.Item key={way}>{way}</List.Item>
                ))}
              </List>
              <Group gap="md">
                <Anchor href={data.tool.docs_url} target="_blank" rel="noopener noreferrer" size="sm">
                  {tx.docs}
                </Anchor>
                <Anchor
                  href={data.tool.download_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  size="sm"
                >
                  {tx.download}
                </Anchor>
              </Group>
            </Stack>
          </Accordion.Panel>
        </Accordion.Item>
      </Accordion>
    </Stack>
  )
}

function PartsTable({ parts, tx }: { parts: LocalCommandPart[]; tx: LocalMessages }) {
  return (
    <Table verticalSpacing="xs" layout="fixed">
      <Table.Tbody>
        {parts.map((part, i) => (
          <Table.Tr key={`${i}-${part.args[0]}`}>
            <Table.Td w="38%" style={{ verticalAlign: 'top' }}>
              <Code style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                {part.args.join(' ')}
              </Code>
            </Table.Td>
            <Table.Td style={{ verticalAlign: 'top' }}>
              <Text size="sm">{part.key ? (tx.explain[part.key] ?? '') : ''}</Text>
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  )
}

/**
 * Under a job: the command it stood for. Closed until asked for, so the log
 * stays the first thing to see, and nothing is fetched for a job nobody asks about.
 */
export function JobLocalCommand({ jobId }: { jobId: string }) {
  const tx = useLocalTexts()
  const [open, setOpen] = useState(false)
  const { data, isLoading, isError } = useQuery({
    queryKey: ['local-command', 'job', jobId],
    queryFn: async () => (await api.get<LocalCommandData>(`/jobs/${jobId}/local-command`)).data,
    enabled: open,
    staleTime: Infinity,
    retry: false,
  })

  return (
    <Stack gap="xs">
      <Group>
        <Button size="xs" variant="subtle" onClick={() => setOpen((o) => !o)}>
          {open ? tx.hide : tx.show}
        </Button>
      </Group>
      {open && isLoading && <Loader size="xs" />}
      {open && isError && (
        <Text size="sm" c="dimmed">
          {tx.incomplete}
        </Text>
      )}
      {open && data && <LocalCommandView data={data} />}
    </Stack>
  )
}

/**
 * Next to a form: the command as the form stands, following every change. The
 * API builds it with the worker's own function, so the preview is the command
 * the job will run — less the server's paths and the password.
 */
export function LocalCommandPreview({
  kind,
  params,
  fileName,
}: {
  kind: string
  params: Record<string, unknown>
  fileName?: string | null
}) {
  const tx = useLocalTexts()
  // Typing a file name or an EPSG code should not send a request per keystroke.
  const [request] = useDebouncedValue({ kind, params, file_name: fileName ?? null }, 350)
  const { data, isError } = useQuery({
    queryKey: ['local-command', 'preview', JSON.stringify(request)],
    queryFn: async () => (await api.post<LocalCommandData>('/local-command', request)).data,
    placeholderData: keepPreviousData,
    retry: false,
    staleTime: 60_000,
  })

  if (isError || !data) {
    return (
      <Stack gap={4}>
        <Text fw={600}>{tx.title}</Text>
        <Text size="sm" c="dimmed">
          {tx.incomplete}
        </Text>
      </Stack>
    )
  }
  return <LocalCommandView data={data} />
}
