import {
  Accordion,
  Alert,
  Anchor,
  Badge,
  Box,
  Button,
  Card,
  Code,
  FileInput,
  Group,
  List,
  NumberInput,
  Paper,
  Select,
  SimpleGrid,
  Stack,
  Table,
  Text,
  Textarea,
  Timeline,
  Title,
} from '@mantine/core'
import { IconArrowRight, IconCheck, IconDownload, IconLoader, IconPlayerPlay, IconX } from '@tabler/icons-react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Fragment, useState } from 'react'
import { Link } from 'react-router'

import { FilePick } from '../components/file-pick'
import { ModelViewer } from '../components/ili-viewer'
import { JobPanel } from '../components/job-panel'
import { TransformResult, Verdict } from '../components/umlt-result'
import { api, errorMessage, type Job, type Material, type OutputFormat, type Upload } from '../lib/api'
import { asParam, chosen, NO_FILE, type FileRef } from '../lib/file-ref'
import {
  apiPath,
  serviceRequest,
  type CheckResult,
  type SetupInfo,
  type TransformReport,
  type ValidationVerdict,
} from '../lib/umlt'
import { useI18n } from '../state/language-context'

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])

type StageKey = 'import' | 'setup' | 'check' | 'transform' | 'export'
const STAGES: StageKey[] = ['import', 'setup', 'check', 'transform', 'export']
type StageStatus = 'waiting' | 'running' | 'done' | 'failed' | 'stopped'
type Stage = { status: StageStatus; jobId?: string; error?: string }

type Example = {
  key: string
  title_en: string
  title_de: string
  description_en: string
  description_de: string
  original_data: string
  source_model: string
  target_model: string
  rules: string
  umlt: string
  output_format: string
  srs_code: number
}

type ImportLayer = {
  layer: string
  class: string | null
  read: number
  written: number
  fields: string[]
  ignored: string[]
  unfilled: string[]
  problems: { message: string; count: number }[]
  note?: string
}
type ImportReport = {
  layers: ImportLayer[]
  rule_errors: string[]
  objects: number
  model: string
  transfer_file: string | null
  validation: ValidationVerdict | null
}

async function waitFor(jobId: string): Promise<Job> {
  for (;;) {
    const job = (await api.get<Job>(`/jobs/${jobId}`)).data
    if (TERMINAL.has(job.status)) return job
    await new Promise((resolve) => setTimeout(resolve, 1500))
  }
}

/** Thrown to stop the chain at a stage; the message is shown at that stage. */
class StageFailed extends Error {}

/**
 * Full MDDTWR — the whole chain of the model-driven data transfer with
 * restructuring, from a GIS format to a GIS format.
 *
 * The page adds no transformation logic of its own. It chains five server
 * steps that exist on their own as well: element D reading (ogr_to_interlis),
 * the set-up and DoTransform of the semantic transformation page, and element
 * D writing (interlis_to_ogr). Each step shows its tool log, so what happened
 * between the two GIS files can be followed element by element.
 */
export function MddtwrPage() {
  const { t, lang } = useI18n()
  const m = t.mddtwr

  const [exampleKey, setExampleKey] = useState<string | null>(null)
  const [original, setOriginal] = useState<FileRef>(NO_FILE)
  const [originalFile, setOriginalFile] = useState<File | null>(null)
  const [originalLabel, setOriginalLabel] = useState<string | null>(null)
  const [sourceModel, setSourceModel] = useState<FileRef>(NO_FILE)
  const [targetModel, setTargetModel] = useState<FileRef>(NO_FILE)
  const [umlt, setUmlt] = useState('')
  const [rules, setRules] = useState('')
  const [format, setFormat] = useState<string>('GeoJSON')
  const [srs, setSrs] = useState(2056)
  const [error, setError] = useState<string | null>(null)

  const [stages, setStages] = useState<Record<StageKey, Stage> | null>(null)
  const [importReport, setImportReport] = useState<ImportReport | null>(null)
  const [setup, setSetup] = useState<SetupInfo | null>(null)
  const [check, setCheck] = useState<CheckResult | null>(null)
  const [doTransform, setDoTransform] = useState<string | null>(null)
  const [report, setReport] = useState<TransformReport | null>(null)

  const { data: materials } = useQuery({
    queryKey: ['materials'],
    queryFn: async () => (await api.get<Material[]>('/materials')).data,
  })
  const models = (materials ?? []).filter((x) => x.kind === 'ili')
  const { data: examples } = useQuery({
    queryKey: ['mddtwr-examples'],
    queryFn: async () => (await api.get<Example[]>('/mddtwr/examples')).data,
  })
  const { data: formats } = useQuery({
    queryKey: ['formats'],
    queryFn: async () => (await api.get<OutputFormat[]>('/formats')).data,
  })

  const uploadOriginal = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData()
      form.append('file', file)
      return (await api.post<Upload>('/uploads', form)).data
    },
    onSuccess: (upload) => {
      setOriginal({ upload_id: upload.id, material_key: null })
      setError(null)
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const loadExample = (key: string | null) => {
    setExampleKey(key)
    const example = examples?.find((e) => e.key === key)
    if (!example) return
    setOriginal({ upload_id: null, material_key: example.original_data })
    setOriginalFile(null)
    setOriginalLabel(example.original_data.split('/').pop() ?? example.original_data)
    setSourceModel({ upload_id: null, material_key: example.source_model })
    setTargetModel({ upload_id: null, material_key: example.target_model })
    setUmlt(example.umlt)
    setRules(example.rules)
    setFormat(example.output_format)
    setSrs(example.srs_code)
  }

  const missing = [
    !chosen(original) && 'original',
    !chosen(sourceModel) && 'sourceModel',
    !chosen(targetModel) && 'targetModel',
    !umlt.trim() && 'mapping',
  ].filter(Boolean) as string[]

  const mark = (key: StageKey, stage: Stage) =>
    setStages((previous) => ({ ...(previous as Record<StageKey, Stage>), [key]: stage }))

  const runChain = useMutation({
    mutationFn: async () => {
      setStages(Object.fromEntries(STAGES.map((s) => [s, { status: 'waiting' }])) as Record<StageKey, Stage>)
      setImportReport(null)
      setSetup(null)
      setCheck(null)
      setDoTransform(null)
      setReport(null)
      let current: StageKey = 'import'
      try {
        // 1. Element D, reading.
        mark('import', { status: 'running' })
        const importJob = (await api.post<{ id: string }>('/jobs/mddtwr/import', {
          source_model: asParam(sourceModel), original_data: asParam(original), srs_code: srs, rules,
        })).data.id
        mark('import', { status: 'running', jobId: importJob })
        const imported = await waitFor(importJob)
        const importInfo = (await api.get<{ report: ImportReport | null }>(`/mddtwr/imports/${importJob}`)).data
        setImportReport(importInfo.report)
        if (imported.status !== 'succeeded') throw new StageFailed(imported.error ?? '')
        mark('import', { status: 'done', jobId: importJob })

        // 2. The semantic transformation's set-up, fed with the transfer file.
        current = 'setup'
        mark('setup', { status: 'running' })
        const setupJob = (await api.post<{ id: string }>('/jobs/umlt/setup', {
          source_model: asParam(sourceModel), target_model: asParam(targetModel),
          source_data: { job_id: importJob }, srs_code: srs,
        })).data.id
        mark('setup', { status: 'running', jobId: setupJob })
        const setUp = await waitFor(setupJob)
        if (setUp.status !== 'succeeded') throw new StageFailed(setUp.error ?? '')
        const setupInfo = (await api.get<SetupInfo>(`/transform/setups/${setupJob}`)).data
        setSetup(setupInfo)
        mark('setup', { status: 'done', jobId: setupJob })

        // 3. The mapping rules against both models.
        current = 'check'
        mark('check', { status: 'running' })
        const checked = (await api.post<CheckResult>('/transform/check', {
          setup_job_id: setupJob, name: exampleKey ?? 'mddtwr', umlt,
        })).data
        setCheck(checked)
        if (!checked.ok || !checked.do_transform) throw new StageFailed(m.checkFailed)
        mark('check', { status: 'done' })

        // 4. DoTransform, sent to the set-up's mdWFS like on the transformation page.
        current = 'transform'
        mark('transform', { status: 'running' })
        setDoTransform(checked.do_transform)
        const reply = await serviceRequest(apiPath(setupInfo.endpoint), { method: 'POST', body: checked.do_transform })
        if (reply.status !== 202 || !reply.jobId) throw new StageFailed(t.transform.run.refused)
        mark('transform', { status: 'running', jobId: reply.jobId })
        const transformed = await waitFor(reply.jobId)
        if (transformed.status !== 'succeeded') throw new StageFailed(transformed.error ?? '')
        setReport((await api.get<TransformReport>(`/transform/results/${reply.jobId}`)).data)
        mark('transform', { status: 'done', jobId: reply.jobId })

        // 5. Element D, writing.
        current = 'export'
        mark('export', { status: 'running' })
        const exportJob = (await api.post<{ id: string }>('/jobs/mddtwr/export', {
          result_job_id: reply.jobId, output_format: format,
        })).data.id
        mark('export', { status: 'running', jobId: exportJob })
        const exported = await waitFor(exportJob)
        if (exported.status !== 'succeeded') throw new StageFailed(exported.error ?? '')
        mark('export', { status: 'done', jobId: exportJob })
      } catch (err) {
        const message = err instanceof StageFailed ? err.message : errorMessage(err)
        setStages((previous) => {
          const next = { ...(previous as Record<StageKey, Stage>) }
          next[current] = { ...next[current], status: 'failed', error: message }
          for (const key of STAGES.slice(STAGES.indexOf(current) + 1)) next[key] = { status: 'stopped' }
          return next
        })
      }
    },
  })

  const chain = [
    { label: m.chain.original, tool: 'SHP · GPKG · GeoJSON …' },
    { label: m.chain.readIn, tool: 'ogr2ogr · ili2gpkg' },
    { label: m.chain.transfer, tool: 'XTF / ITF' },
    { label: m.chain.check, tool: 'ilivalidator' },
    { label: m.chain.transformation, tool: 'UMLT', strong: true },
    { label: m.chain.check, tool: 'ilivalidator' },
    { label: m.chain.writeOut, tool: 'ili2gpkg · ogr2ogr' },
    { label: m.chain.output, tool: 'SHP · GPKG · GeoJSON …' },
  ]
  const exampleInfo = examples?.find((e) => e.key === exampleKey)
  const running = runChain.isPending

  return (
    <Stack>
      <Title order={2}>{m.title}</Title>
      <Text c="dimmed" size="sm">
        {m.intro}
      </Text>

      <Paper withBorder p="xs" radius="md">
        <Group gap={6} wrap="wrap" justify="center">
          {chain.map((item, index) => (
            <Fragment key={index}>
              {index > 0 && <IconArrowRight size={14} color="var(--mantine-color-dimmed)" />}
              <Box ta="center">
                <Badge variant={item.strong ? 'filled' : 'light'} color={item.strong ? 'grape' : 'gray'} tt="none">
                  {item.tool}
                </Badge>
                <Text size="xs" c="dimmed">
                  {item.label}
                </Text>
              </Box>
            </Fragment>
          ))}
        </Group>
      </Paper>

      <Alert color="blue" variant="light" title={m.provide.title}>
        <List type="ordered" size="sm" spacing={4}>
          <List.Item>{m.provide.original}</List.Item>
          <List.Item>{m.provide.sourceModel}</List.Item>
          <List.Item>{m.provide.targetModel}</List.Item>
          <List.Item>{m.provide.mapping}</List.Item>
        </List>
        <Text size="sm" mt="xs">
          {m.provide.boundary}
        </Text>
      </Alert>

      {error && (
        <Alert color="red" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Card withBorder>
        <Stack>
          <Select
            label={m.example}
            description={m.exampleHint}
            placeholder={m.examplePlaceholder}
            data={(examples ?? []).map((e) => ({ value: e.key, label: lang === 'de' ? e.title_de : e.title_en }))}
            value={exampleKey}
            onChange={loadExample}
            clearable
          />
          {exampleInfo && (
            <Text size="sm" c="dimmed">
              {lang === 'de' ? exampleInfo.description_de : exampleInfo.description_en}
            </Text>
          )}

          <SimpleGrid cols={{ base: 1, md: 3 }}>
            <Stack gap={4}>
              <FileInput
                label={`1 · ${m.original}`}
                placeholder={m.originalUpload}
                accept=".zip,.gpkg,.geojson,.json,.fgb,.csv,.kml,.gml,.dxf,.gpx"
                value={originalFile}
                onChange={(file) => {
                  setOriginalFile(file)
                  setOriginalLabel(null)
                  setExampleKey(null)
                  if (file) uploadOriginal.mutate(file)
                  else setOriginal(NO_FILE)
                }}
              />
              {originalLabel && original.material_key && (
                <Text size="xs" c="dimmed">
                  {m.originalFromExample(originalLabel)}
                </Text>
              )}
            </Stack>
            <FilePick
              label={`2 · ${m.sourceModel}`}
              accept=".ili"
              materials={models}
              value={sourceModel}
              onChange={setSourceModel}
              uploadLabel={m.uploadModel}
              chooseLabel={m.chooseCourseFile}
            />
            <FilePick
              label={`3 · ${m.targetModel}`}
              accept=".ili"
              materials={models}
              value={targetModel}
              onChange={setTargetModel}
              uploadLabel={m.uploadModel}
              chooseLabel={m.chooseCourseFile}
            />
          </SimpleGrid>

          <Stack gap={4}>
            <Textarea
              label={`4 · ${m.mapping}`}
              description={m.mappingHint}
              value={umlt}
              onChange={(e) => setUmlt(e.currentTarget.value)}
              autosize
              minRows={6}
              maxRows={18}
              styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 12 } }}
            />
            <Group gap="xs">
              <FileInput
                size="xs"
                w={260}
                placeholder={m.mappingUpload}
                accept=".ilit,.txt"
                onChange={(file) => {
                  if (file) void file.text().then(setUmlt)
                }}
              />
              <Anchor component={Link} to="/app/transformation" size="xs">
                {m.openInTransform}
              </Anchor>
            </Group>
          </Stack>

          <Textarea
            label={m.rules}
            description={m.rulesHint}
            value={rules}
            onChange={(e) => setRules(e.currentTarget.value)}
            autosize
            minRows={2}
            maxRows={8}
            placeholder="stzh.poi_bauernhofladen_view -> FarmShop"
            styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 12 } }}
          />

          <Group align="flex-end">
            <Select
              label={m.format}
              data={(formats ?? []).filter((f) => f.code !== 'PostgreSQL').map((f) => ({ value: f.code, label: f.label }))}
              value={format}
              onChange={(v) => v && setFormat(v)}
              allowDeselect={false}
              w={240}
            />
            <NumberInput
              label={m.srs}
              description={m.srsHint}
              value={srs}
              onChange={(v) => setSrs(typeof v === 'number' ? v : 2056)}
              min={1024}
              max={999999}
              allowDecimal={false}
              w={300}
            />
            <Button
              leftSection={<IconPlayerPlay size={16} />}
              disabled={missing.length > 0 || uploadOriginal.isPending}
              loading={running}
              onClick={() => runChain.mutate()}
            >
              {m.run}
            </Button>
          </Group>
          {missing.length > 0 && (
            <Text size="xs" c="dimmed">
              {m.missing}
              {missing.map((key) => m.missingNames[key]).join(', ')}
            </Text>
          )}
        </Stack>
      </Card>

      {stages && (
        <Card withBorder>
          <Timeline bulletSize={24} lineWidth={2} active={-1}>
            {STAGES.map((key) => {
              const stage = stages[key]
              const color =
                stage.status === 'done' ? 'teal' : stage.status === 'failed' ? 'red' : stage.status === 'running' ? 'blue' : 'gray'
              const icon =
                stage.status === 'done' ? (
                  <IconCheck size={14} />
                ) : stage.status === 'failed' ? (
                  <IconX size={14} />
                ) : stage.status === 'running' ? (
                  <IconLoader size={14} />
                ) : null
              return (
                <Timeline.Item
                  key={key}
                  color={color}
                  bullet={icon}
                  title={
                    <Group gap="xs">
                      <Text fw={600} size="sm">
                        {m.stages[key]}
                      </Text>
                      <Badge size="xs" variant="light" color={color}>
                        {m.status[stage.status]}
                      </Badge>
                    </Group>
                  }
                >
                  <Text size="xs" c="dimmed">
                    {m.stages[`${key}Tools` as const]}
                  </Text>
                  {stage.error && (
                    <Text size="sm" c="red" mt={4}>
                      {stage.error}
                    </Text>
                  )}
                  <Box mt="xs">
                    {key === 'import' && importReport && <ImportDetails report={importReport} jobId={stage.jobId} />}
                    {key === 'setup' && setup && (
                      <ModelViewer
                        setupId={setup.id}
                        sourceName={setup.source.name}
                        targetName={setup.target.name}
                        t={t.transform.viewer}
                        size="xs"
                      />
                    )}
                    {key === 'check' && check && !check.ok && (
                      <Stack gap={2}>
                        {check.diagnostics
                          .filter((d) => d.severity === 'error')
                          .slice(0, 12)
                          .map((d, i) => (
                            <Text key={i} size="sm">
                              <Code>{[d.action, d.target].filter(Boolean).join(' · ') || `line ${d.line}`}</Code> {d.message}
                            </Text>
                          ))}
                      </Stack>
                    )}
                    {key === 'transform' && report && setup && (
                      <TransformResult report={report} setup={setup} doTransform={doTransform} t={t.transform} />
                    )}
                    {key === 'export' && stage.status === 'done' && stage.jobId && (
                      <Group gap="xs">
                        <Text size="sm">{m.exportDone}</Text>
                        <Button
                          size="xs"
                          leftSection={<IconDownload size={14} />}
                          component="a"
                          href={`/api/v1/mddtwr/exports/${stage.jobId}/files/export.zip`}
                          download
                        >
                          {m.downloadExport}
                        </Button>
                      </Group>
                    )}
                  </Box>
                  {stage.jobId && (
                    <Accordion variant="contained" mt="xs" chevronPosition="left">
                      <Accordion.Item value="log">
                        <Accordion.Control>
                          <Text size="xs">{m.log}</Text>
                        </Accordion.Control>
                        <Accordion.Panel>
                          <JobPanel jobId={stage.jobId} />
                        </Accordion.Panel>
                      </Accordion.Item>
                    </Accordion>
                  )}
                </Timeline.Item>
              )
            })}
          </Timeline>
        </Card>
      )}
    </Stack>
  )
}

/** What the reading end made of the original dataset, layer by layer. */
function ImportDetails({ report, jobId }: { report: ImportReport; jobId?: string }) {
  const { t } = useI18n()
  const r = t.mddtwr.importReport
  return (
    <Stack gap="xs">
      <Table withTableBorder fz="sm" verticalSpacing={4}>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>{r.layer}</Table.Th>
            <Table.Th>{r.cls}</Table.Th>
            <Table.Th>{r.objects}</Table.Th>
            <Table.Th>{r.fields}</Table.Th>
            <Table.Th>{r.unfilled}</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {report.layers.map((layer) => (
            <Table.Tr key={layer.layer}>
              <Table.Td>
                <Code>{layer.layer}</Code>
              </Table.Td>
              <Table.Td>
                {layer.class ? (
                  layer.class.split('.').pop()
                ) : (
                  <Text size="sm" c="orange">
                    {r.notLoaded}
                    {layer.note ? ` — ${layer.note}` : ''}
                  </Text>
                )}
              </Table.Td>
              <Table.Td>{layer.class ? `${layer.written} / ${layer.read}` : '—'}</Table.Td>
              <Table.Td>
                <Text size="xs">{layer.fields.join(', ')}</Text>
                {layer.ignored.length > 0 && (
                  <Text size="xs" c="dimmed">
                    {r.ignored(layer.ignored.length)}
                  </Text>
                )}
              </Table.Td>
              <Table.Td>
                <Text size="xs">{layer.unfilled.join(', ') || '—'}</Text>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
      {report.rule_errors.length > 0 && (
        <Alert color="orange" title={r.ruleErrors}>
          {report.rule_errors.join(' · ')}
        </Alert>
      )}
      {report.layers.some((l) => l.problems.length) && (
        <Alert color="yellow" title={r.problems}>
          <List size="xs">
            {report.layers.flatMap((l) =>
              l.problems.map((p, i) => (
                <List.Item key={`${l.layer}-${i}`}>
                  {p.count} × {p.message}
                </List.Item>
              )),
            )}
          </List>
        </Alert>
      )}
      {report.validation && (
        <Verdict verdict={report.validation} title={r.verdict(report.model)} t={t.transform} />
      )}
      {jobId && report.transfer_file && (
        <Group>
          <Button
            size="xs"
            variant="default"
            leftSection={<IconDownload size={14} />}
            component="a"
            href={`/api/v1/mddtwr/imports/${jobId}/files/${report.transfer_file}`}
            download
          >
            {r.download}
          </Button>
        </Group>
      )}
    </Stack>
  )
}
