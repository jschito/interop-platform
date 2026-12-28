import {
  ActionIcon,
  Alert,
  Badge,
  Button,
  Code,
  Divider,
  Group,
  Modal,
  ScrollArea,
  Select,
  Stack,
  Table,
  Text,
  TextInput,
  Textarea,
} from '@mantine/core'
import { IconPlus, IconTrash } from '@tabler/icons-react'
import { useMemo, useRef, useState } from 'react'

import type { Messages } from '../i18n'
import {
  ensureInput,
  findClass,
  removeAssignment,
  setAssignment,
  upsertMap,
  type Diagnostic,
  type FunctionInfo,
  type MappingState,
  type ModelInfo,
  type ValueMapState,
} from '../lib/umlt'
import type { RuleTarget } from './umlt-canvas'

const ORIGIN_COLOR: Record<string, string> = { literature: 'blue', lecture: 'teal', platform: 'gray' }

type Props = {
  rule: RuleTarget
  source: ModelInfo
  state: MappingState
  functions: FunctionInfo[]
  diagnostics: Diagnostic[]
  lang: 'de' | 'en'
  t: Messages['transform']
  onSave: (next: MappingState) => void
  onClose: () => void
}

/**
 * One AssignmentDefinition: `outputPin->Attribute := expression`.
 *
 * The expression is text, because that is what it is in UMLT — but nobody has
 * to type a path or remember a function name: clicking a source attribute or a
 * function inserts it at the cursor. A rule that uses a value map shows the
 * map right here, since the map is half of the rule.
 */
export function UmltRuleEditor({ rule, source, state, functions, diagnostics, lang, t, onSave, onClose }: Props) {
  const targetPath = `${rule.pin}->${rule.attribute?.name ?? rule.role?.name ?? ''}`
  const current = state.actions.find((a) => a.name === rule.action)?.assignments.find((a) => a.target === targetPath)
  // The editor works on a copy: picking an attribute of a class that is not a
  // pin yet has to create the pin, and Cancel has to undo that too.
  const [draft, setDraft] = useState<MappingState>(state)
  const [expr, setExpr] = useState(current?.expr ?? '')
  const [picked, setPicked] = useState<string | null>(null)
  const field = useRef<HTMLTextAreaElement>(null)

  const insert = (text: string) => {
    const el = field.current
    const at = el ? [el.selectionStart ?? expr.length, el.selectionEnd ?? expr.length] : [expr.length, expr.length]
    const next = expr.slice(0, at[0]) + text + expr.slice(at[1])
    setExpr(next)
    // Put the cursor after what was inserted — or between the parentheses of a
    // function, where the next thing is going to be typed.
    const open = text.indexOf('(')
    const caret = at[0] + (open >= 0 && text.endsWith(')') ? open + 1 : text.length)
    requestAnimationFrame(() => {
      el?.focus()
      el?.setSelectionRange(caret, caret)
    })
  }

  const insertPath = (qname: string, member: string) => {
    const cls = findClass(source, qname)
    if (!cls) return
    const made = ensureInput(draft, cls)
    setDraft(made.state)
    insert(`${made.pin}->${member}`)
  }

  const mapName = /ValueMapper(?:\.map)?\s*\([^,]*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)/.exec(expr)?.[1] ?? null
  const valueMap = mapName ? (draft.maps.find((m) => m.name === mapName) ?? null) : null
  const setMap = (map: ValueMapState) => setDraft(upsertMap(draft, map))

  const allowed = rule.attribute?.type.kind === 'enum' ? (rule.attribute.type.values ?? []) : []
  const issues = diagnostics.filter((d) => d.action === rule.action && d.target === targetPath)
  const chosen = functions.find((f) => f.name === picked)

  const sourceItems = useMemo(
    () =>
      source.classes
        .filter((c) => c.kind === 'class')
        .map((c) => ({
          cls: c,
          pin: draft.inputs.find((p) => p.cls === c.qname)?.name ?? null,
        })),
    [source, draft.inputs],
  )

  const save = () => {
    const text = expr.trim()
    onSave(text ? setAssignment(draft, rule.action, targetPath, text) : removeAssignment(draft, rule.action, targetPath))
  }

  return (
    <Modal
      opened
      onClose={onClose}
      size="xl"
      title={
        <Group gap="xs">
          <Text fw={600} ff="monospace">
            {targetPath}
          </Text>
          <Badge variant="light" tt="none">
            {rule.attribute?.type.label ?? `→ ${rule.role?.target.split('.').pop()}`}
          </Badge>
          {rule.attribute?.mandatory && (
            <Badge color="red" variant="light">
              MANDATORY
            </Badge>
          )}
        </Group>
      }
    >
      <Stack gap="sm">
        <Textarea
          ref={field}
          label={t.rule.expression}
          description={rule.role ? t.rule.roleHint : t.rule.expressionHint}
          value={expr}
          onChange={(e) => setExpr(e.currentTarget.value)}
          autosize
          minRows={2}
          maxRows={6}
          autoFocus
          styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 13 } }}
          placeholder={rule.role ? 'inputPin->role' : 'inputPin->attribute'}
        />
        <Code block style={{ fontSize: 12 }}>
          {targetPath} := {expr.trim() || '…'};
        </Code>

        {issues.map((issue, i) => (
          <Alert key={i} color={issue.severity === 'error' ? 'red' : issue.severity === 'warning' ? 'yellow' : 'blue'} p="xs">
            <Text size="sm">{issue.message}</Text>
          </Alert>
        ))}

        {allowed.length > 0 && (
          <Group gap={6}>
            <Text size="xs" c="dimmed">
              {t.rule.constant}
            </Text>
            {allowed.map((value) => (
              <Button key={value} size="compact-xs" variant="default" onClick={() => setExpr(`#${value}`)}>
                #{value}
              </Button>
            ))}
          </Group>
        )}

        <Divider label={t.rule.sourceAttributes} labelPosition="left" />
        <ScrollArea.Autosize mah={170}>
          <Stack gap={6}>
            {sourceItems.map(({ cls, pin }) => (
              <Group key={cls.qname} gap={6} align="center">
                <Text size="xs" fw={600} w={150} truncate title={cls.qname}>
                  {pin ?? cls.name}
                </Text>
                {cls.attributes.map((a) => (
                  <Button
                    key={a.name}
                    size="compact-xs"
                    variant="light"
                    title={a.type.label}
                    onClick={() => insertPath(cls.qname, a.name)}
                  >
                    {a.name}
                  </Button>
                ))}
                {cls.roles.map((r) => (
                  <Button
                    key={`r:${r.name}`}
                    size="compact-xs"
                    variant="light"
                    color="orange"
                    title={`→ ${r.target}`}
                    onClick={() => insertPath(cls.qname, r.name)}
                  >
                    → {r.name}
                  </Button>
                ))}
              </Group>
            ))}
          </Stack>
        </ScrollArea.Autosize>

        <Divider label={t.rule.functions} labelPosition="left" />
        <Group align="flex-end" gap="xs">
          <Select
            style={{ flex: 1 }}
            searchable
            placeholder={t.rule.pickFunction}
            aria-label={t.rule.functions}
            data={functions.map((f) => ({ value: f.name, label: f.signature }))}
            value={picked}
            onChange={setPicked}
            comboboxProps={{ withinPortal: true }}
          />
          <Button
            variant="default"
            disabled={!chosen}
            onClick={() => chosen && insert(`${chosen.name}()`)}
          >
            {t.rule.insert}
          </Button>
        </Group>
        {chosen && (
          <Text component="div" size="sm" c="dimmed">
            <Badge size="xs" mr={6} color={ORIGIN_COLOR[chosen.origin]} variant="light">
              {t.rule.origin[chosen.origin]}
            </Badge>
            {lang === 'de' ? chosen.doc_de : chosen.doc_en}
          </Text>
        )}

        {mapName && (
          <>
            <Divider label={`MAP ${mapName}`} labelPosition="left" />
            {!valueMap ? (
              <Button
                variant="light"
                size="xs"
                leftSection={<IconPlus size={14} />}
                onClick={() => setMap({ name: mapName, entries: [{ key: '', value: '' }] })}
              >
                {t.rule.createMap(mapName)}
              </Button>
            ) : (
              <>
                <Text size="xs" c="dimmed">
                  {t.rule.mapHint}
                </Text>
                <Table withRowBorders={false} verticalSpacing={2}>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>{t.rule.mapKey}</Table.Th>
                      <Table.Th>{t.rule.mapValue}</Table.Th>
                      <Table.Th w={32} />
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {valueMap.entries.map((entry, index) => {
                      const change = (patch: Partial<typeof entry>) =>
                        setMap({
                          ...valueMap,
                          entries: valueMap.entries.map((e, i) => (i === index ? { ...e, ...patch } : e)),
                        })
                      return (
                        <Table.Tr key={index}>
                          <Table.Td>
                            <TextInput
                              size="xs"
                              aria-label={t.rule.mapKey}
                              value={entry.key}
                              onChange={(e) => change({ key: e.currentTarget.value })}
                            />
                          </Table.Td>
                          <Table.Td>
                            {allowed.length > 0 ? (
                              <Select
                                size="xs"
                                aria-label={t.rule.mapValue}
                                data={allowed}
                                value={entry.value || null}
                                onChange={(v) => change({ value: v ?? '' })}
                                error={entry.value !== '' && !allowed.includes(entry.value)}
                                comboboxProps={{ withinPortal: true }}
                              />
                            ) : (
                              <TextInput
                                size="xs"
                                aria-label={t.rule.mapValue}
                                value={entry.value}
                                onChange={(e) => change({ value: e.currentTarget.value })}
                              />
                            )}
                          </Table.Td>
                          <Table.Td>
                            <ActionIcon
                              size="sm"
                              variant="subtle"
                              color="red"
                              aria-label={t.rule.removeEntry}
                              onClick={() =>
                                setMap({ ...valueMap, entries: valueMap.entries.filter((_, i) => i !== index) })
                              }
                            >
                              <IconTrash size={14} />
                            </ActionIcon>
                          </Table.Td>
                        </Table.Tr>
                      )
                    })}
                  </Table.Tbody>
                </Table>
                <Button
                  variant="subtle"
                  size="compact-xs"
                  leftSection={<IconPlus size={12} />}
                  onClick={() => setMap({ ...valueMap, entries: [...valueMap.entries, { key: '', value: '' }] })}
                  style={{ alignSelf: 'flex-start' }}
                >
                  {t.rule.addEntry}
                </Button>
              </>
            )}
          </>
        )}

        <Group justify="space-between" mt="sm">
          <Button
            variant="subtle"
            color="red"
            disabled={!current}
            onClick={() => onSave(removeAssignment(state, rule.action, targetPath))}
          >
            {t.rule.remove}
          </Button>
          <Group gap="xs">
            <Button variant="default" onClick={onClose}>
              {t.rule.cancel}
            </Button>
            <Button onClick={save}>{t.rule.save}</Button>
          </Group>
        </Group>
      </Stack>
    </Modal>
  )
}
