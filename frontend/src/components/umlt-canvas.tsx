import {
  ActionIcon,
  Badge,
  Box,
  Button,
  Group,
  Menu,
  Paper,
  Select,
  Stack,
  Text,
  TextInput,
  Tooltip,
} from '@mantine/core'
import {
  IconAlertTriangle,
  IconCircleX,
  IconDots,
  IconFilter,
  IconPencil,
  IconX,
} from '@tabler/icons-react'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'

import type { Messages } from '../i18n'
import {
  ensureInput,
  ensureOutput,
  findClass,
  mergeActions,
  prune,
  referencedPaths,
  removeAssignment,
  setAssignment,
  setDriving,
  setWhere,
  splitAction,
  suggestRule,
  upsertMap,
  type ActionState,
  type AttributeInfo,
  type ClassInfo,
  type Diagnostic,
  type MappingState,
  type ModelInfo,
  type RoleInfo,
} from '../lib/umlt'

/** What the pointer is carrying from the source side. */
type Carried = { cls: ClassInfo; attribute?: AttributeInfo; role?: RoleInfo }

/** A row of a target class that a rule can be written for. */
export type RuleTarget = {
  action: string
  pin: string
  cls: ClassInfo
  attribute?: AttributeInfo
  role?: RoleInfo
}

type Line = { key: string; from: string; to: string; computed: boolean }
type Point = { x: number; y: number }

const ROW_HEIGHT = 30

const KIND_COLOR: Record<string, string> = {
  text: 'gray', numeric: 'blue', enum: 'grape', boolean: 'grape', date: 'cyan',
  coord: 'teal', polyline: 'teal', surface: 'teal', area: 'teal',
}

function TypeBadge({ label, kind }: { label?: string; kind: string }) {
  return (
    <Badge size="xs" variant="light" color={KIND_COLOR[kind] ?? 'gray'} tt="none" maw={150} style={{ flexShrink: 0 }}>
      {label ?? kind}
    </Badge>
  )
}

function shortName(qname: string): string {
  return qname.split('.').pop() ?? qname
}

type Props = {
  source: ModelInfo
  target: ModelInfo
  state: MappingState
  onChange: (next: MappingState) => void
  diagnostics: Diagnostic[]
  counts: Record<string, number>
  onEditRule: (target: RuleTarget) => void
  t: Messages['transform']
}

/**
 * The mapping as a diagram: source classes on the left, target classes on the
 * right, one curve per value that flows from an attribute to a rule.
 *
 * It is the UMLT activity diagram reduced to what a reader follows with a
 * finger. Each framed group on the right is one TRAFO_ACTION with its output
 * pins; the classes on the left become input pins the moment something is
 * dragged from them. Control flow is not drawn — the actions run top to bottom.
 */
export function UmltCanvas({ source, target, state, onChange, diagnostics, counts, onEditRule, t }: Props) {
  const container = useRef<HTMLDivElement>(null)
  const rows = useRef(new Map<string, HTMLElement>())
  const [anchors, setAnchors] = useState<Record<string, Point>>({})
  const [carried, setCarried] = useState<Carried | null>(null)
  const [pointer, setPointer] = useState<Point | null>(null)
  const [hover, setHover] = useState<string | null>(null)

  const register = useCallback(
    (key: string) => (el: HTMLElement | null) => {
      if (el) rows.current.set(key, el)
      else rows.current.delete(key)
    },
    [],
  )

  // Where each row's connection point is, relative to the canvas. Measured
  // after layout, and again whenever the layout can have moved.
  const measure = useCallback(() => {
    const box = container.current?.getBoundingClientRect()
    if (!box) return
    const next: Record<string, Point> = {}
    rows.current.forEach((el, key) => {
      const r = el.getBoundingClientRect()
      next[key] = { x: (key.startsWith('s:') ? r.right : r.left) - box.left, y: r.top + r.height / 2 - box.top }
    })
    setAnchors((prev) => {
      const keys = Object.keys(next)
      const same =
        keys.length === Object.keys(prev).length &&
        keys.every((k) => prev[k] && Math.abs(prev[k].x - next[k].x) < 0.5 && Math.abs(prev[k].y - next[k].y) < 0.5)
      return same ? prev : next
    })
  }, [])

  useLayoutEffect(() => {
    measure()
  }, [measure, state, source, target])

  useEffect(() => {
    const observer = new ResizeObserver(measure)
    if (container.current) observer.observe(container.current)
    window.addEventListener('resize', measure)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', measure)
    }
  }, [measure])

  const pinOf = useMemo(() => {
    const map = new Map<string, string>()
    state.inputs.forEach((p) => p.cls && map.set(p.cls, p.name))
    return map
  }, [state.inputs])
  const classOfPin = useMemo(() => {
    const map = new Map<string, string>()
    state.inputs.forEach((p) => p.cls && map.set(p.name, p.cls))
    return map
  }, [state.inputs])

  const lines = useMemo(() => {
    const out: Line[] = []
    for (const action of state.actions) {
      for (const rule of action.assignments) {
        const [pin, member] = rule.target.split('->')
        const to = `t:${action.name}:${pin}:${member}`
        for (const ref of referencedPaths(rule.expr)) {
          const cls = classOfPin.get(ref.pin)
          if (!cls) continue
          out.push({
            key: `${to}<${ref.pin}.${ref.member}`,
            from: `s:${cls}:${ref.member}`,
            to,
            computed: rule.expr.trim() !== `${ref.pin}->${ref.member}`,
          })
        }
      }
    }
    return out
  }, [state.actions, classOfPin])

  // ------------------------------------------------------------ connecting

  const connect = useCallback(
    (what: Carried, where: { action: string | null; cls: ClassInfo; attribute?: AttributeInfo; role?: RoleInfo }) => {
      let next = state
      let actionName = where.action
      let outPin: string
      if (actionName) {
        const action = next.actions.find((a) => a.name === actionName)
        outPin = action?.outputs.find((p) => next.outputs.find((o) => o.name === p)?.cls === where.cls.qname) ?? ''
      } else {
        const made = ensureOutput(next, where.cls)
        next = made.state
        actionName = made.action
        outPin = made.pin
      }
      if (!outPin || !actionName) return
      const input = ensureInput(next, what.cls)
      next = input.state

      let expr: string
      let attention = false
      if (where.role) {
        // A role takes an object. A source role names it; a source attribute
        // stands for the object it belongs to.
        expr = what.role ? `${input.pin}->${what.role.name}` : input.pin
      } else if (where.attribute && what.attribute) {
        const action = next.actions.find((a) => a.name === actionName)
        const drivingPin = action?.inputs.find((p) => p !== input.pin) ?? null
        const drivingClass = drivingPin ? findClass(source, classOfPin.get(drivingPin) ?? null) : undefined
        const points = drivingClass?.attributes.filter((a) => a.type.kind === 'coord') ?? []
        const label = drivingPin && points.length === 1 ? `${drivingPin}->${points[0].name}` : null
        const suggestion = suggestRule(next, input.pin, what.attribute, where.attribute, label)
        expr = suggestion.expr
        attention = suggestion.needsAttention
        if (suggestion.map) next = upsertMap(next, suggestion.map)
      } else {
        return
      }
      const member = where.attribute?.name ?? where.role?.name ?? ''
      next = setAssignment(next, actionName, `${outPin}->${member}`, expr)
      onChange(next)
      if (attention) {
        onEditRule({ action: actionName, pin: outPin, cls: where.cls, attribute: where.attribute, role: where.role })
      }
    },
    [state, onChange, onEditRule, source, classOfPin],
  )

  // Dragging: the pointer is followed on the window, so the gesture survives
  // leaving the row it started on. Releasing over a target row connects.
  useEffect(() => {
    if (!carried) return
    const move = (event: PointerEvent) => {
      const box = container.current?.getBoundingClientRect()
      if (box) setPointer({ x: event.clientX - box.left, y: event.clientY - box.top })
    }
    const up = (event: PointerEvent) => {
      const under = document.elementFromPoint(event.clientX, event.clientY)
      const el = under?.closest<HTMLElement>('[data-drop]')
      const cls = el ? findClass(target, el.dataset.cls ?? null) : undefined
      // A press on a row's own buttons (edit, remove) is that button's business.
      if (el && cls && !under?.closest('button')) {
        const member = el.dataset.member ?? ''
        connect(carried, {
          action: el.dataset.action || null,
          cls,
          attribute: el.dataset.kind === 'attribute' ? cls.attributes.find((a) => a.name === member) : undefined,
          role: el.dataset.kind === 'role' ? cls.roles.find((r) => r.name === member) : undefined,
        })
        setCarried(null)
      }
      // Released elsewhere: the source stays picked up, so pressing on a target
      // row afterwards still connects — the same thing without having to drag.
      setPointer(null)
    }
    const key = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setCarried(null)
        setPointer(null)
      }
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', up)
    window.addEventListener('keydown', key)
    return () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', up)
      window.removeEventListener('keydown', key)
    }
  }, [carried, connect, target])

  const carriedKey = carried ? `s:${carried.cls.qname}:${carried.attribute?.name ?? carried.role?.name}` : null

  // ---------------------------------------------------------------- source

  const sourceColumn = source.classes
    .filter((c) => c.kind === 'class')
    .map((cls) => {
      const pin = pinOf.get(cls.qname)
      const where = state.inputs.find((p) => p.name === pin)?.where ?? ''
      // Class hierarchies are read on the source side; only writing into one is unsupported.
      return (
        <Paper key={cls.qname} withBorder p={0} radius="md">
          <Group justify="space-between" px="sm" py={6} wrap="nowrap" bg="var(--mantine-color-default-hover)">
            <Box style={{ minWidth: 0 }}>
              <Text fw={600} size="sm" truncate>
                {cls.name}
              </Text>
              <Text size="xs" c="dimmed" truncate>
                {pin ? `IN ${pin}` : t.canvas.notAPin}
              </Text>
            </Box>
            <Badge size="xs" variant="outline" color="gray" style={{ flexShrink: 0 }}>
              {t.canvas.objects(counts[cls.qname] ?? 0)}
            </Badge>
          </Group>
          {pin && (
            <TextInput
              size="xs"
              px="sm"
              py={4}
              leftSection={<IconFilter size={12} />}
              placeholder={t.canvas.wherePlaceholder(pin)}
              aria-label={t.canvas.whereLabel(cls.name)}
              defaultValue={where}
              key={`${pin}:${where}`}
              onBlur={(e) => {
                const value = e.currentTarget.value.trim()
                if (value !== (where ?? '')) onChange(setWhere(state, pin, value))
              }}
              styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)' } }}
            />
          )}
          {[...cls.attributes.map((a) => ({ attribute: a })), ...cls.roles.map((r) => ({ role: r }))].map((item) => {
            const name = 'attribute' in item ? item.attribute.name : item.role.name
            const key = `s:${cls.qname}:${name}`
            const used = lines.some((l) => l.from === key)
            const active = carriedKey === key
            return (
              <Group
                key={key}
                ref={register(key)}
                justify="space-between"
                wrap="nowrap"
                gap={6}
                px="sm"
                h={ROW_HEIGHT}
                onPointerDown={(event) => {
                  event.preventDefault()
                  setCarried({ cls, ...item })
                }}
                onMouseEnter={() => setHover(key)}
                onMouseLeave={() => setHover(null)}
                role="button"
                tabIndex={0}
                aria-pressed={active}
                aria-label={t.canvas.pickSource(cls.name, name)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault()
                    setCarried(active ? null : { cls, ...item })
                  }
                }}
                style={{
                  cursor: 'grab',
                  borderTop: '1px solid var(--mantine-color-default-border)',
                  background: active ? 'var(--mantine-color-blue-light)' : undefined,
                  touchAction: 'none',
                  userSelect: 'none',
                }}
              >
                <Text size="sm" truncate c={used ? undefined : 'dimmed'} style={{ minWidth: 0 }}>
                  {'role' in item ? `→ ${name}` : name}
                </Text>
                <Group gap={6} wrap="nowrap">
                  {'attribute' in item ? (
                    <TypeBadge label={item.attribute.type.label} kind={item.attribute.type.kind} />
                  ) : (
                    <Badge size="xs" variant="light" color="orange" tt="none">
                      {shortName(item.role.target)}
                    </Badge>
                  )}
                  <Box
                    w={10}
                    h={10}
                    style={{
                      borderRadius: 5,
                      flexShrink: 0,
                      background: used ? 'var(--mantine-color-blue-6)' : 'var(--mantine-color-gray-5)',
                    }}
                  />
                </Group>
              </Group>
            )
          })}
        </Paper>
      )
    })

  // ---------------------------------------------------------------- target

  const issuesFor = (action: string, targetPath: string) =>
    diagnostics.filter((d) => d.action === action && d.target === targetPath && d.severity !== 'info')

  // Plain functions, not components: declared inside the render they would be
  // new component types on every pass, and every row would remount.
  const targetRow = (props: {
    action: ActionState | null
    pin: string
    cls: ClassInfo
    attribute?: AttributeInfo
    role?: RoleInfo
  }) => {
    const { action, pin, cls, attribute, role } = props
    const name = attribute?.name ?? role?.name ?? ''
    const key = `t:${action?.name ?? '-'}:${pin}:${name}`
    const targetPath = `${pin}->${name}`
    const rule = action?.assignments.find((a) => a.target === targetPath)
    const issues = action ? issuesFor(action.name, targetPath) : []
    const missing = Boolean(!rule && action && attribute?.mandatory)
    const worst = issues.some((i) => i.severity === 'error') ? 'error' : issues.length ? 'warning' : null
    const lit = hover !== null && lines.some((l) => l.to === key && l.from === hover)
    return (
      <Group
        key={key}
        ref={register(key)}
        data-drop={key}
        data-action={action?.name ?? ''}
        data-cls={cls.qname}
        data-member={name}
        data-kind={attribute ? 'attribute' : 'role'}
        justify="space-between"
        wrap="nowrap"
        gap={6}
        px="sm"
        h={ROW_HEIGHT}
        onMouseEnter={() => setHover(key)}
        onMouseLeave={() => setHover(null)}
        style={{
          borderTop: '1px solid var(--mantine-color-default-border)',
          background: lit
            ? 'var(--mantine-color-blue-light)'
            : carried
              ? 'var(--mantine-color-green-light)'
              : undefined,
          cursor: carried ? 'copy' : undefined,
        }}
      >
        <Group gap={6} wrap="nowrap" style={{ minWidth: 0, flex: '0 1 46%' }}>
          <Box
            w={10}
            h={10}
            style={{
              borderRadius: 5,
              flexShrink: 0,
              background: rule
                ? 'var(--mantine-color-blue-6)'
                : missing
                  ? 'var(--mantine-color-red-6)'
                  : 'var(--mantine-color-gray-5)',
            }}
          />
          <Text size="sm" truncate fw={attribute?.mandatory ? 600 : 400} title={attribute?.mandatory ? 'MANDATORY' : undefined}>
            {role ? `→ ${name}` : name}
            {attribute?.mandatory ? ' *' : ''}
          </Text>
          {attribute ? (
            <TypeBadge label={attribute.type.label} kind={attribute.type.kind} />
          ) : (
            <Badge size="xs" variant="light" color="orange" tt="none">
              {shortName(role?.target ?? '')}
            </Badge>
          )}
        </Group>
        <Group gap={4} wrap="nowrap" style={{ minWidth: 0, flex: '1 1 54%' }} justify="flex-end">
          {rule ? (
            <Text size="xs" ff="monospace" truncate title={rule.expr} style={{ minWidth: 0 }}>
              := {rule.expr}
            </Text>
          ) : (
            <Text size="xs" c={missing ? 'red' : 'dimmed'}>
              {missing ? t.canvas.mandatoryMissing : t.canvas.noRule}
            </Text>
          )}
          {worst && (
            <Tooltip label={issues.map((i) => i.message).join(' · ')} multiline maw={360}>
              {worst === 'error' ? (
                <IconCircleX size={16} color="var(--mantine-color-red-6)" style={{ flexShrink: 0 }} />
              ) : (
                <IconAlertTriangle size={16} color="var(--mantine-color-yellow-7)" style={{ flexShrink: 0 }} />
              )}
            </Tooltip>
          )}
          <ActionIcon
            size="sm"
            variant="subtle"
            aria-label={t.canvas.editRule(name)}
            onClick={(event) => {
              event.stopPropagation()
              let next = state
              let actionName = action?.name
              let outPin = pin
              if (!actionName) {
                const made = ensureOutput(next, cls)
                next = made.state
                actionName = made.action
                outPin = made.pin
                onChange(next)
              }
              onEditRule({ action: actionName, pin: outPin, cls, attribute, role })
            }}
          >
            <IconPencil size={14} />
          </ActionIcon>
          {rule && action && (
            <ActionIcon
              size="sm"
              variant="subtle"
              color="red"
              aria-label={t.canvas.removeRule(name)}
              onClick={(event) => {
                event.stopPropagation()
                onChange(removeAssignment(state, action.name, targetPath))
              }}
            >
              <IconX size={14} />
            </ActionIcon>
          )}
        </Group>
      </Group>
    )
  }

  const targetClass = (action: ActionState | null, pin: string, cls: ClassInfo) => {
    return (
      <Paper
        key={`${action?.name ?? '-'}:${pin}`}
        withBorder
        p={0}
        radius="md"
        style={{ borderStyle: action ? 'solid' : 'dashed' }}
      >
        <Group justify="space-between" px="sm" py={6} wrap="nowrap" bg="var(--mantine-color-default-hover)">
          <Box style={{ minWidth: 0 }}>
            <Text fw={600} size="sm" truncate>
              {cls.name}
            </Text>
            <Text size="xs" c="dimmed" truncate>
              {action ? `OUT ${pin}` : t.canvas.notProduced}
            </Text>
          </Box>
          {action && state.actions.length > 1 && (
            <Menu position="bottom-end" withinPortal>
              <Menu.Target>
                <ActionIcon size="sm" variant="subtle" aria-label={t.canvas.classMenu(cls.name)}>
                  <IconDots size={14} />
                </ActionIcon>
              </Menu.Target>
              <Menu.Dropdown>
                <Menu.Label>{t.canvas.createTogether}</Menu.Label>
                {state.actions
                  .filter((a) => a.name !== action.name)
                  .map((other) => (
                    <Menu.Item key={other.name} onClick={() => onChange(mergeActions(state, other.name, action.name))}>
                      {t.canvas.mergeInto(other.name)}
                    </Menu.Item>
                  ))}
                {action.outputs.length > 1 && (
                  <Menu.Item onClick={() => onChange(splitAction(state, action.name, pin))}>
                    {t.canvas.ownAction}
                  </Menu.Item>
                )}
              </Menu.Dropdown>
            </Menu>
          )}
        </Group>
        {cls.unsupported.length > 0 && (
          <Text size="xs" c="orange" px="sm" py={4}>
            {t.canvas.unsupported}
          </Text>
        )}
        {cls.attributes.map((attribute) => targetRow({ action, pin, cls, attribute }))}
        {cls.roles.map((role) => targetRow({ action, pin, cls, role }))}
      </Paper>
    )
  }

  const produced = new Set(state.outputs.map((p) => p.cls))
  const idle = target.classes.filter((c) => c.kind === 'class' && !produced.has(c.qname))

  const targetColumn = (
    <Stack gap="sm">
      {state.actions.map((action) => {
        const errors = diagnostics.filter(
          (d) => d.action === action.name && d.severity === 'error' && !d.target?.includes('->'),
        )
        return (
          <Paper key={action.name} withBorder p="xs" radius="md" bg="var(--mantine-color-body)">
            <Group justify="space-between" mb={6} wrap="nowrap" gap="xs">
              <Text size="xs" fw={700} ff="monospace" truncate>
                TRAFO_ACTION {action.name}
              </Text>
              {action.inputs.length > 0 && (
                <Select
                  size="xs"
                  w={190}
                  aria-label={t.canvas.runsPer}
                  leftSection={<Text size="xs">{t.canvas.perObject}</Text>}
                  leftSectionWidth={62}
                  data={action.inputs.map((p) => ({ value: p, label: shortName(classOfPin.get(p) ?? p) }))}
                  value={action.inputs[0]}
                  onChange={(value) => value && onChange(setDriving(state, action.name, value))}
                  allowDeselect={false}
                  comboboxProps={{ withinPortal: true }}
                />
              )}
            </Group>
            {errors.map((e, i) => (
              <Text key={i} size="xs" c="red" mb={4}>
                {e.message}
              </Text>
            ))}
            <Stack gap="xs">
              {action.outputs.map((pin) => {
                const cls = findClass(target, state.outputs.find((p) => p.name === pin)?.cls ?? null)
                return cls ? targetClass(action, pin, cls) : null
              })}
            </Stack>
          </Paper>
        )
      })}
      {idle.map((cls) => targetClass(null, cls.name, cls))}
    </Stack>
  )

  // ------------------------------------------------------------------ draw

  const curve = (a: Point, b: Point) => {
    const bend = Math.max(40, (b.x - a.x) / 2)
    return `M ${a.x} ${a.y} C ${a.x + bend} ${a.y}, ${b.x - bend} ${b.y}, ${b.x} ${b.y}`
  }
  const start = carriedKey ? anchors[carriedKey] : undefined

  return (
    <Box ref={container} pos="relative">
      <Box
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(220px, 5fr) minmax(48px, 1.2fr) minmax(300px, 7fr)',
          alignItems: 'start',
        }}
      >
        <Stack gap="sm">
          <Text size="xs" fw={700} tt="uppercase" c="dimmed">
            {t.canvas.sourceModel(source.name)}
          </Text>
          {sourceColumn}
        </Stack>
        <Box />
        <Stack gap="sm">
          <Text size="xs" fw={700} tt="uppercase" c="dimmed">
            {t.canvas.targetModel(target.name)}
          </Text>
          {targetColumn}
        </Stack>
      </Box>

      <svg
        width="100%"
        height="100%"
        style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'visible' }}
        aria-hidden
      >
        {lines.map((line) => {
          const a = anchors[line.from]
          const b = anchors[line.to]
          if (!a || !b) return null
          const lit = hover === line.from || hover === line.to
          return (
            <path
              key={line.key}
              d={curve(a, b)}
              fill="none"
              stroke={line.computed ? 'var(--mantine-color-grape-6)' : 'var(--mantine-color-blue-6)'}
              strokeWidth={lit ? 3 : 1.6}
              strokeDasharray={line.computed ? '6 4' : undefined}
              opacity={hover && !lit ? 0.25 : 0.9}
            />
          )
        })}
        {start && pointer && (
          <path d={curve(start, pointer)} fill="none" stroke="var(--mantine-color-green-6)" strokeWidth={2} />
        )}
      </svg>

      <Group mt="sm" gap="lg">
        <Group gap={6}>
          <svg width="34" height="8" aria-hidden>
            <line x1="0" y1="4" x2="34" y2="4" stroke="var(--mantine-color-blue-6)" strokeWidth="2" />
          </svg>
          <Text size="xs" c="dimmed">
            {t.canvas.legendCopy}
          </Text>
        </Group>
        <Group gap={6}>
          <svg width="34" height="8" aria-hidden>
            <line x1="0" y1="4" x2="34" y2="4" stroke="var(--mantine-color-grape-6)" strokeWidth="2" strokeDasharray="6 4" />
          </svg>
          <Text size="xs" c="dimmed">
            {t.canvas.legendComputed}
          </Text>
        </Group>
        {carried && (
          <Button size="compact-xs" variant="light" color="gray" onClick={() => setCarried(null)}>
            {t.canvas.cancelPick(carried.attribute?.name ?? carried.role?.name ?? '')}
          </Button>
        )}
        {state.actions.length > 0 && (
          <Button
            size="compact-xs"
            variant="subtle"
            color="gray"
            leftSection={<IconX size={12} />}
            onClick={() => onChange(prune({ ...state, actions: [], maps: [], virtual_associations: [] }))}
          >
            {t.canvas.clear}
          </Button>
        )}
      </Group>
    </Box>
  )
}
