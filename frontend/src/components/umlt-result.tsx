import {
  Accordion,
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Code,
  Group,
  Loader,
  Paper,
  SimpleGrid,
  Stack,
  Table,
  Tabs,
  Text,
  ThemeIcon,
  Title,
} from '@mantine/core'
import { IconArrowRight, IconCircleCheck, IconCircleX, IconDownload, IconSend } from '@tabler/icons-react'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import type { Messages } from '../i18n'
import {
  apiPath,
  displayUrl,
  serviceRequest,
  type ModelInfo,
  type ServiceReply,
  type SetupInfo,
  type TransformReport,
  type ValidationVerdict,
  isGeometry,
} from '../lib/umlt'

type T = Messages['transform']

// ---------------------------------------------------------------- verdict

export function Verdict({ verdict, title, t }: { verdict: ValidationVerdict | null; title: string; t: T }) {
  if (!verdict || !verdict.ran) {
    return (
      <Alert color="gray" title={title}>
        {t.report.notValidated}
      </Alert>
    )
  }
  return (
    <Alert
      color={verdict.ok ? 'teal' : 'red'}
      title={title}
      icon={verdict.ok ? <IconCircleCheck size={18} /> : <IconCircleX size={18} />}
    >
      <Text size="sm">
        {verdict.ok ? t.report.valid : t.report.invalid(verdict.errors)}
        {verdict.warnings > 0 ? ` · ${t.report.warnings(verdict.warnings)}` : ''}
        {verdict.tool_version ? ` · ilivalidator ${verdict.tool_version}` : ''}
      </Text>
      {verdict.findings.length > 0 && (
        <Stack gap={4} mt="xs">
          {verdict.findings.slice(0, 12).map((finding, index) => (
            <Text component="div" key={index} size="sm">
              <Badge size="xs" mr={6} color={finding.severity === 'error' ? 'red' : 'yellow'} variant="light">
                {finding.count}×
              </Badge>
              {finding.message}
              {finding.examples.length > 0 && (
                <Text span c="dimmed" size="xs">
                  {' '}
                  — {t.report.objects}: {finding.examples.join(', ')}
                </Text>
              )}
            </Text>
          ))}
        </Stack>
      )}
    </Alert>
  )
}

// ------------------------------------------------------------- map preview

type Geometry = { type: string; coordinates: unknown }
type Feature = { id?: string; geometry: Geometry | null; properties: Record<string, unknown> }

function ring(points: number[][], project: (p: number[]) => string): string {
  return points.map((p, i) => `${i === 0 ? 'M' : 'L'}${project(p)}`).join(' ') + ' Z'
}

function extend(box: number[], coords: unknown): void {
  if (!Array.isArray(coords)) return
  if (typeof coords[0] === 'number') {
    const [x, y] = coords as number[]
    box[0] = Math.min(box[0], x)
    box[1] = Math.min(box[1], y)
    box[2] = Math.max(box[2], x)
    box[3] = Math.max(box[3], y)
    return
  }
  coords.forEach((c) => extend(box, c))
}

const PALETTE = ['blue', 'teal', 'grape', 'orange', 'red', 'cyan']

/**
 * The features of every geometric class of a WFS, drawn in the dataset's own
 * coordinates. There is deliberately no basemap: the data are synthetic or
 * local, and what matters is their shape before and after — lines on the left,
 * surfaces on the right.
 */
export function WfsSketch({ endpoint, model, title, t }: { endpoint: string; model: ModelInfo; title: string; t: T }) {
  const classes = model.classes.filter((c) => c.kind === 'class' && c.attributes.some((a) => isGeometry(a.type.kind)))
  const { data, isLoading } = useQuery({
    queryKey: ['umlt-sketch', endpoint],
    queryFn: async () => {
      const layers: { name: string; features: Feature[] }[] = []
      for (const cls of classes) {
        const reply = await serviceRequest(
          `${apiPath(endpoint)}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=${encodeURIComponent(cls.name)}` +
            '&OUTPUTFORMAT=application/json&COUNT=2000',
        )
        if (reply.status !== 200) continue
        layers.push({ name: cls.name, features: (JSON.parse(reply.body) as { features: Feature[] }).features })
      }
      return layers
    },
    staleTime: Infinity,
  })

  const box = [Infinity, Infinity, -Infinity, -Infinity]
  data?.forEach((layer) => layer.features.forEach((f) => f.geometry && extend(box, f.geometry.coordinates)))
  const empty = !data || !Number.isFinite(box[0])
  const width = 420
  const height = 300
  const pad = 14
  const spanX = Math.max(box[2] - box[0], 1e-6)
  const spanY = Math.max(box[3] - box[1], 1e-6)
  const scale = Math.min((width - 2 * pad) / spanX, (height - 2 * pad) / spanY)
  const offsetX = (width - spanX * scale) / 2
  const offsetY = (height - spanY * scale) / 2
  // North is up: the second ordinate grows upwards, SVG's y downwards.
  const project = (p: number[]) =>
    `${(offsetX + (p[0] - box[0]) * scale).toFixed(1)},${(height - offsetY - (p[1] - box[1]) * scale).toFixed(1)}`

  const shapes: React.ReactNode[] = []
  data?.forEach((layer, layerIndex) => {
    const color = `var(--mantine-color-${PALETTE[layerIndex % PALETTE.length]}-6)`
    layer.features.forEach((feature, index) => {
      const g = feature.geometry
      if (!g) return
      const key = `${layer.name}.${index}`
      const label = `${layer.name} ${feature.id ?? ''}`
      if (g.type === 'Point') {
        const [x, y] = project(g.coordinates as number[]).split(',')
        shapes.push(
          <circle key={key} cx={x} cy={y} r={3.5} fill={color}>
            <title>{label}</title>
          </circle>,
        )
      } else if (g.type === 'LineString') {
        const d = (g.coordinates as number[][]).map((p, i) => `${i === 0 ? 'M' : 'L'}${project(p)}`).join(' ')
        shapes.push(
          <path key={key} d={d} fill="none" stroke={color} strokeWidth={1.6}>
            <title>{label}</title>
          </path>,
        )
      } else if (g.type === 'Polygon' || g.type === 'MultiPolygon') {
        const polygons = g.type === 'Polygon' ? [g.coordinates as number[][][]] : (g.coordinates as number[][][][])
        const d = polygons.map((rings) => rings.map((r) => ring(r, project)).join(' ')).join(' ')
        shapes.push(
          <path key={key} d={d} fill={color} fillOpacity={0.28} fillRule="evenodd" stroke={color} strokeWidth={1.2}>
            <title>{label}</title>
          </path>,
        )
      }
    })
  })

  return (
    <Paper withBorder p="sm" radius="md">
      <Text size="sm" fw={600} mb={4}>
        {title}
      </Text>
      {isLoading ? (
        <Loader size="sm" />
      ) : empty ? (
        <Text size="sm" c="dimmed">
          {t.map.empty}
        </Text>
      ) : (
        <>
          <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label={title}>
            {shapes}
          </svg>
          <Group gap="sm" mt={4}>
            {data?.map((layer, i) => (
              <Group key={layer.name} gap={4}>
                <Box w={10} h={10} bg={`${PALETTE[i % PALETTE.length]}.6`} style={{ borderRadius: 2 }} />
                <Text size="xs" c="dimmed">
                  {layer.name} ({layer.features.length})
                </Text>
              </Group>
            ))}
          </Group>
        </>
      )}
    </Paper>
  )
}

// ------------------------------------------------------------ service panel

type ServiceCall = { key: string; label: string; note: string; method: 'GET' | 'POST'; path: string; shown: string; body?: string }

/**
 * The transformation as the mdWFS literature tells it: a sequence of requests.
 * Each one is sent for real when its button is pressed, and the answer is
 * shown as it arrived — including the ExceptionReport when a request is wrong.
 */
export function ServicePanel({
  setup,
  report,
  doTransform,
  t,
}: {
  setup: SetupInfo
  report: TransformReport | null
  doTransform: string | null
  t: T
}) {
  const [replies, setReplies] = useState<Record<string, ServiceReply | 'loading'>>({})
  const md = apiPath(setup.endpoint)
  const firstClass = setup.target.classes.find((c) => c.kind === 'class')?.name ?? ''

  const calls: ServiceCall[] = [
    {
      key: 'caps',
      label: 'mdWFS · GetCapabilities',
      note: t.service.capsNote,
      method: 'GET',
      path: `${md}?SERVICE=MDWFS&REQUEST=GetCapabilities`,
      shown: displayUrl(setup.endpoint, '?SERVICE=MDWFS&REQUEST=GetCapabilities'),
    },
    {
      key: 'describe',
      label: 'mdWFS · DescribeFeatureType (XMI)',
      note: t.service.describeNote,
      method: 'GET',
      path: `${md}?SERVICE=MDWFS&REQUEST=DescribeFeatureType&TYPENAME=${setup.source.name}&OUTPUTFORMAT=XMI`,
      shown: displayUrl(
        setup.endpoint,
        `?SERVICE=MDWFS&REQUEST=DescribeFeatureType&TYPENAME=${setup.source.name}&OUTPUTFORMAT=XMI`,
      ),
    },
  ]
  if (report) {
    const wfs = apiPath(report.wfs_endpoint)
    calls.push(
      {
        key: 'wfs-caps',
        label: 'WFS · GetCapabilities',
        note: t.service.wfsCapsNote,
        method: 'GET',
        path: `${wfs}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetCapabilities`,
        shown: displayUrl(report.wfs_endpoint, '?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetCapabilities'),
      },
      {
        key: 'wfs-describe',
        label: 'WFS · DescribeFeatureType',
        note: t.service.wfsDescribeNote,
        method: 'GET',
        path: `${wfs}?SERVICE=WFS&VERSION=2.0.0&REQUEST=DescribeFeatureType&TYPENAMES=${firstClass}`,
        shown: displayUrl(
          report.wfs_endpoint,
          `?SERVICE=WFS&VERSION=2.0.0&REQUEST=DescribeFeatureType&TYPENAMES=${firstClass}`,
        ),
      },
      {
        key: 'wfs-feature',
        label: 'WFS · GetFeature',
        note: t.service.wfsFeatureNote,
        method: 'GET',
        path: `${wfs}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=${firstClass}&COUNT=3`,
        shown: displayUrl(
          report.wfs_endpoint,
          `?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=${firstClass}&COUNT=3`,
        ),
      },
    )
  }

  const send = async (call: ServiceCall) => {
    setReplies((r) => ({ ...r, [call.key]: 'loading' }))
    try {
      const reply = await serviceRequest(call.path, { method: call.method, body: call.body })
      setReplies((r) => ({ ...r, [call.key]: reply }))
    } catch {
      setReplies((r) => ({ ...r, [call.key]: { status: 0, contentType: '', body: t.service.failed } }))
    }
  }

  return (
    <Stack gap="sm">
      <Text size="sm" c="dimmed">
        {t.service.intro}
      </Text>
      <Accordion variant="separated" multiple>
        {calls.slice(0, 2).map((call) => (
          <CallItem key={call.key} call={call} reply={replies[call.key]} onSend={() => send(call)} t={t} />
        ))}
        <Accordion.Item value="dotransform">
          <Accordion.Control>
            <Group gap="xs">
              <Badge variant="light" color="grape">
                POST
              </Badge>
              <Text size="sm" fw={600}>
                mdWFS · DoTransform
              </Text>
            </Group>
          </Accordion.Control>
          <Accordion.Panel>
            <Text size="sm" c="dimmed" mb="xs">
              {t.service.doTransformNote}
            </Text>
            <Code block style={{ fontSize: 11 }}>
              POST {displayUrl(setup.endpoint)}
            </Code>
            <Code block mt={6} style={{ maxHeight: 320, overflow: 'auto', fontSize: 11 }}>
              {doTransform ?? t.service.noRequestYet}
            </Code>
          </Accordion.Panel>
        </Accordion.Item>
        {calls.slice(2).map((call) => (
          <CallItem key={call.key} call={call} reply={replies[call.key]} onSend={() => send(call)} t={t} />
        ))}
      </Accordion>
      {!report && (
        <Text size="sm" c="dimmed">
          {t.service.wfsLater}
        </Text>
      )}
    </Stack>
  )
}

function CallItem({
  call,
  reply,
  onSend,
  t,
}: {
  call: ServiceCall
  reply: ServiceReply | 'loading' | undefined
  onSend: () => void
  t: T
}) {
  return (
    <Accordion.Item value={call.key}>
      <Accordion.Control>
        <Group gap="xs">
          <Badge variant="light">{call.method}</Badge>
          <Text size="sm" fw={600}>
            {call.label}
          </Text>
        </Group>
      </Accordion.Control>
      <Accordion.Panel>
        <Text size="sm" c="dimmed" mb="xs">
          {call.note}
        </Text>
        <Code block style={{ fontSize: 11, wordBreak: 'break-all', whiteSpace: 'pre-wrap' }}>
          {call.shown}
        </Code>
        <Button
          mt="xs"
          size="xs"
          variant="light"
          leftSection={<IconSend size={14} />}
          loading={reply === 'loading'}
          onClick={onSend}
        >
          {t.service.send}
        </Button>
        {reply && reply !== 'loading' && (
          <>
            <Text size="xs" c={reply.status >= 400 || reply.status === 0 ? 'red' : 'dimmed'} mt="xs">
              HTTP {reply.status} · {reply.contentType}
            </Text>
            <Code block mt={4} style={{ maxHeight: 320, overflow: 'auto', fontSize: 11 }}>
              {reply.body.length > 20_000 ? `${reply.body.slice(0, 20_000)}\n…` : reply.body}
            </Code>
          </>
        )}
      </Accordion.Panel>
    </Accordion.Item>
  )
}

// ------------------------------------------------------------------ report

function Stat({ value, label, color }: { value: number | string; label: string; color?: string }) {
  return (
    <Paper withBorder p="sm" radius="md">
      <Text size="xl" fw={700} c={color}>
        {value}
      </Text>
      <Text size="xs" c="dimmed">
        {label}
      </Text>
    </Paper>
  )
}

const FILE_ORDER = ['target.xtf', 'target.itf', 'target.gml', 'target.gpkg', 'mapping.ilit', 'mapping.xmi', 'validation.log', 'report.json']

export function TransformResult({ report, setup, doTransform, t }: { report: TransformReport; setup: SetupInfo; doTransform: string | null; t: T }) {
  const unread = report.coverage.source.flatMap((c) =>
    c.attributes.filter((a) => !a.used).map((a) => `${c.name}.${a.name}`),
  )
  const unfilled = report.coverage.target.flatMap((c) =>
    c.produced ? c.attributes.filter((a) => !a.assigned).map((a) => `${c.name}.${a.name}${a.mandatory ? ' *' : ''}`) : [],
  )
  const notProduced = report.coverage.target.filter((c) => !c.produced).map((c) => c.name)
  const files = FILE_ORDER.filter((f) => report.files.includes(f))

  return (
    <Stack>
      <Verdict verdict={report.validation} title={t.report.targetVerdict(report.target_model)} t={t} />

      <SimpleGrid cols={{ base: 2, sm: 4 }}>
        <Stat value={report.totals.source_objects} label={t.report.sourceObjects} />
        <Stat
          value={report.totals.source_objects_unused}
          label={t.report.notTransferred}
          color={report.totals.source_objects_unused ? 'orange' : undefined}
        />
        <Stat value={report.totals.target_objects} label={t.report.targetObjects} />
        <Stat
          value={report.problems.reduce((n, p) => n + p.count, 0)}
          label={t.report.problems}
          color={report.problems.length ? 'red' : undefined}
        />
      </SimpleGrid>

      <Card withBorder>
        <Title order={5} mb="xs">
          {t.report.downloads}
        </Title>
        <Group gap="xs">
          {files.map((name) => (
            <Button
              key={name}
              size="xs"
              variant={name === report.transfer_file ? 'filled' : 'default'}
              leftSection={<IconDownload size={14} />}
              component="a"
              href={`/api/v1/transform/results/${report.id}/files/${name}`}
              download={name}
            >
              {t.report.file[name] ?? name}
            </Button>
          ))}
        </Group>
        <Text size="xs" c="dimmed" mt="xs">
          {t.report.gmlNote}
        </Text>
      </Card>

      <Tabs defaultValue="what" keepMounted={false}>
        <Tabs.List>
          <Tabs.Tab value="what">{t.report.tabWhat}</Tabs.Tab>
          <Tabs.Tab value="loss">{t.report.tabLoss}</Tabs.Tab>
          <Tabs.Tab value="map">{t.report.tabMap}</Tabs.Tab>
          <Tabs.Tab value="service">{t.report.tabService}</Tabs.Tab>
          <Tabs.Tab value="lineage">{t.report.tabLineage}</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="what" pt="sm">
          <Stack>
            <Table withTableBorder>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>TRAFO_ACTION</Table.Th>
                  <Table.Th>{t.report.runs}</Table.Th>
                  <Table.Th>{t.report.created}</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {report.actions.map((action) => (
                  <Table.Tr key={action.name}>
                    <Table.Td>
                      <Text size="sm" ff="monospace">
                        {action.name}
                      </Text>
                      <Text size="xs" c="dimmed">
                        {action.inputs
                          .map((i) => `${i.cls}${i.kind === 'driving' ? '' : ` (${t.report.join[i.kind] ?? i.kind}${i.via ? ` ${i.via}` : ''})`}`)
                          .join(' + ')}
                      </Text>
                    </Table.Td>
                    <Table.Td>
                      {t.report.runsPer(action.runs, action.driving)}
                      {action.dropped > 0 && (
                        <Text size="xs" c="orange">
                          {t.report.dropped(action.dropped)}
                        </Text>
                      )}
                    </Table.Td>
                    <Table.Td>
                      {Object.entries(action.created)
                        .map(([name, n]) => `${n} × ${name}`)
                        .join(', ') || '—'}
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>

            {report.links.length > 0 && (
              <Table withTableBorder>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>ASSOCIATION</Table.Th>
                    <Table.Th>{t.report.links}</Table.Th>
                    <Table.Th>{t.report.linkHow}</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {report.links.map((link, i) => (
                    <Table.Tr key={i}>
                      <Table.Td>
                        {link.association} ({link.cls} → {link.role})
                      </Table.Td>
                      <Table.Td>{link.count}</Table.Td>
                      <Table.Td>
                        {link.how === 'rule'
                          ? t.report.howRule
                          : link.how === 'same action'
                            ? t.report.howSameAction
                            : t.report.howSource(link.how.replace('source association ', ''))}
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            )}

            {report.problems.length > 0 && (
              <Alert color="red" title={t.report.problemsTitle}>
                <Stack gap={4}>
                  {report.problems.map((problem, i) => (
                    <Text component="div" key={i} size="sm">
                      <Badge size="xs" mr={6} color="red" variant="light">
                        {problem.count}×
                      </Badge>
                      <Text span ff="monospace" size="xs">
                        {[problem.action, problem.target].filter(Boolean).join(' · ')}
                      </Text>{' '}
                      {problem.message}
                      {problem.examples.length > 0 && (
                        <Text span c="dimmed" size="xs">
                          {' '}
                          — {t.report.objects}: {problem.examples.join(', ')}
                        </Text>
                      )}
                    </Text>
                  ))}
                </Stack>
              </Alert>
            )}
            {report.source_validation && (
              <Verdict verdict={report.source_validation} title={t.report.sourceVerdict(report.source_model)} t={t} />
            )}
          </Stack>
        </Tabs.Panel>

        <Tabs.Panel value="loss" pt="sm">
          <Stack>
            <Text size="sm">{t.report.lossIntro}</Text>
            <SimpleGrid cols={{ base: 1, sm: 2 }}>
              <Paper withBorder p="sm" radius="md">
                <Group gap={6} mb={6}>
                  <ThemeIcon size="sm" color="orange" variant="light">
                    <IconArrowRight size={12} />
                  </ThemeIcon>
                  <Text size="sm" fw={600}>
                    {t.report.lostTitle(unread.length)}
                  </Text>
                </Group>
                <Text size="xs" c="dimmed" mb={6}>
                  {t.report.lostText}
                </Text>
                {unread.map((name) => (
                  <Text key={name} size="sm" ff="monospace">
                    {name}
                  </Text>
                ))}
                {report.source
                  .filter((s) => s.objects - s.used > 0)
                  .map((s) => (
                    <Text key={s.cls} size="sm" c="orange" mt={4}>
                      {t.report.objectsLost(s.objects - s.used, s.objects, s.name)}
                    </Text>
                  ))}
              </Paper>
              <Paper withBorder p="sm" radius="md">
                <Group gap={6} mb={6}>
                  <ThemeIcon size="sm" color="red" variant="light">
                    <IconArrowRight size={12} />
                  </ThemeIcon>
                  <Text size="sm" fw={600}>
                    {t.report.missingTitle(unfilled.length + notProduced.length)}
                  </Text>
                </Group>
                <Text size="xs" c="dimmed" mb={6}>
                  {t.report.missingText}
                </Text>
                {unfilled.map((name) => (
                  <Text key={name} size="sm" ff="monospace" c={name.endsWith('*') ? 'red' : undefined}>
                    {name}
                  </Text>
                ))}
                {notProduced.map((name) => (
                  <Text key={name} size="sm" c="dimmed">
                    {t.report.classNotProduced(name)}
                  </Text>
                ))}
              </Paper>
            </SimpleGrid>
          </Stack>
        </Tabs.Panel>

        <Tabs.Panel value="map" pt="sm">
          <SimpleGrid cols={{ base: 1, sm: 2 }}>
            <WfsSketch endpoint={`${setup.endpoint}/source/wfs`} model={setup.source} title={t.map.source(setup.source.name)} t={t} />
            <WfsSketch endpoint={report.wfs_endpoint} model={setup.target} title={t.map.target(setup.target.name)} t={t} />
          </SimpleGrid>
          <Text size="xs" c="dimmed" mt="xs">
            {t.map.note(report.srs_code)}
          </Text>
        </Tabs.Panel>

        <Tabs.Panel value="service" pt="sm">
          <ServicePanel setup={setup} report={report} doTransform={doTransform} t={t} />
        </Tabs.Panel>

        <Tabs.Panel value="lineage" pt="sm">
          <Text size="sm" c="dimmed" mb="xs">
            {t.report.lineageIntro}
          </Text>
          <Table withTableBorder striped>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t.report.targetObject}</Table.Th>
                <Table.Th>TRAFO_ACTION</Table.Th>
                <Table.Th>{t.report.madeFrom}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {report.lineage.slice(0, 200).map((row, i) => (
                <Table.Tr key={i}>
                  <Table.Td>
                    {row.cls} <Code>{row.tid}</Code>
                  </Table.Td>
                  <Table.Td>{row.action}</Table.Td>
                  <Table.Td>{row.sources.map((s) => `${s.cls} ${s.tid}`).join(' + ')}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
          {(report.lineage_truncated || report.lineage.length > 200) && (
            <Text size="xs" c="dimmed" mt={4}>
              {t.report.lineageTruncated}
            </Text>
          )}
        </Tabs.Panel>
      </Tabs>
    </Stack>
  )
}
