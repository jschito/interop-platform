import {
  Accordion,
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Code,
  Group,
  List,
  NumberInput,
  Paper,
  Select,
  SimpleGrid,
  Stack,
  Stepper,
  Tabs,
  Text,
  TextInput,
  Textarea,
  Title,
} from '@mantine/core'
import { IconArrowRight, IconPlayerPlay } from '@tabler/icons-react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Fragment, useCallback, useEffect, useMemo, useState } from 'react'

import { FederalDataNotice } from '../components/federal-data'
import { FilePick } from '../components/file-pick'
import { ModelViewer } from '../components/ili-viewer'
import { JobPanel } from '../components/job-panel'
import { UmltCanvas, type RuleTarget } from '../components/umlt-canvas'
import { TransformResult, ServicePanel, Verdict, WfsSketch } from '../components/umlt-result'
import { UmltRuleEditor } from '../components/umlt-rule-editor'
import { api, errorMessage, type Job, type Material } from '../lib/api'
import { chosen, NO_FILE, type FileRef } from '../lib/file-ref'
import {
  apiPath,
  emptyMapping,
  serviceRequest,
  type CheckResult,
  type ExampleInfo,
  type FunctionInfo,
  type MappingState,
  type SetupInfo,
  type TransformReport,
} from '../lib/umlt'
import { useI18n } from '../state/language-context'

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])
const DRAFT_KEY = 'interop.umlt.draft'


/** What survives a reload of the tab: which set-up, and the mapping as text. */
type Draft = { setupId: string; umlt: string }

function loadDraft(): Draft | null {
  try {
    return JSON.parse(sessionStorage.getItem(DRAFT_KEY) ?? 'null') as Draft | null
  } catch {
    return null
  }
}

function saveDraft(draft: Draft | null): void {
  try {
    if (draft) sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft))
    else sessionStorage.removeItem(DRAFT_KEY)
  } catch {
    // Storage can be unavailable; the page works without it.
  }
}

/**
 * Semantic transformation — element E of the MDDTWR, with UMLT and mdWFS.
 *
 * Three steps, because the method has three: agree on the two models (and
 * load data written against the first), describe how one becomes the other,
 * and let the description be executed and judged. The page keeps the method's
 * own vocabulary visible throughout — pins, actions, DoTransform — so that
 * what is clicked here can be found again in the literature.
 */
export function TransformPage() {
  const { t: all, lang } = useI18n()
  const t = all.transform
  const [step, setStep] = useState(0)
  const [error, setError] = useState<string | null>(null)

  // ---- step 1: set-up -----------------------------------------------------
  const [sourceModel, setSourceModel] = useState<FileRef>(NO_FILE)
  const [targetModel, setTargetModel] = useState<FileRef>(NO_FILE)
  const [sourceData, setSourceData] = useState<FileRef>(NO_FILE)
  const [srs, setSrs] = useState<number>(2056)
  const [exampleKey, setExampleKey] = useState<string | null>(null)
  const [setupJobId, setSetupJobId] = useState<string | null>(() => loadDraft()?.setupId ?? null)

  const { data: materials } = useQuery({
    queryKey: ['materials'],
    queryFn: async () => (await api.get<Material[]>('/materials')).data,
  })
  const { data: examples } = useQuery({
    queryKey: ['umlt-examples'],
    queryFn: async () => (await api.get<ExampleInfo[]>('/transform/examples')).data,
  })
  const { data: functions } = useQuery({
    queryKey: ['umlt-functions'],
    queryFn: async () => (await api.get<FunctionInfo[]>('/transform/functions')).data,
    staleTime: Infinity,
  })
  const models = (materials ?? []).filter((m) => m.kind === 'ili')
  const transfers = (materials ?? []).filter((m) => m.kind === 'xtf' || m.kind === 'xml')

  const { data: setupJob } = useQuery({
    queryKey: ['job', setupJobId],
    queryFn: async () => (await api.get<Job>(`/jobs/${setupJobId}`)).data,
    enabled: Boolean(setupJobId),
    refetchInterval: (query) => (TERMINAL.has(query.state.data?.status ?? '') ? false : 1500),
    retry: false,
  })
  const setupReady = setupJob?.status === 'succeeded'
  const { data: setup } = useQuery({
    queryKey: ['umlt-setup', setupJobId],
    queryFn: async () => (await api.get<SetupInfo>(`/transform/setups/${setupJobId}`)).data,
    enabled: Boolean(setupJobId) && setupReady,
    staleTime: Infinity,
    retry: false,
  })

  // ---- step 2: mapping ----------------------------------------------------
  const [mapping, setMapping] = useState<MappingState | null>(null)
  const [text, setText] = useState('')
  const [textDirty, setTextDirty] = useState(false)
  const [textOnly, setTextOnly] = useState(false)
  const [check, setCheck] = useState<CheckResult | null>(null)
  const [view, setView] = useState<string | null>('diagram')
  const [editing, setEditing] = useState<RuleTarget | null>(null)
  const [resultName, setResultName] = useState('result')

  const startSetup = useMutation({
    mutationFn: async () =>
      (
        await api.post<Job>('/jobs/umlt/setup', {
          source_model: sourceModel,
          target_model: targetModel,
          source_data: sourceData,
          srs_code: srs,
        })
      ).data,
    onSuccess: (job) => {
      setError(null)
      setMapping(null)
      setText('')
      setCheck(null)
      setTextOnly(false)
      setTransformJobId(null)
      saveDraft(null)
      setSetupJobId(job.id)
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const applyCheck = useCallback((result: CheckResult, fromText: boolean) => {
    setCheck(result)
    if (result.syntax_error) return
    if (result.umlt !== null && !fromText) setText(result.umlt)
    if (fromText) {
      if (result.graphical && result.mapping) {
        setMapping(result.mapping)
        setTextOnly(false)
        if (result.umlt !== null) setText(result.umlt)
        setTextDirty(false)
      } else {
        // Valid UMLT the diagram cannot show (see syntax.normalize on the server).
        setTextOnly(true)
        setTextDirty(false)
      }
    }
  }, [])

  const runCheck = useCallback(
    async (body: { mapping?: MappingState; umlt?: string }, fromText: boolean) => {
      if (!setupJobId) return null
      const result = (
        await api.post<CheckResult>('/transform/check', { setup_job_id: setupJobId, name: resultName, ...body })
      ).data
      applyCheck(result, fromText)
      return result
    },
    [setupJobId, resultName, applyCheck],
  )

  // A fresh set-up starts with an empty mapping — or with the draft this tab
  // left behind, which has to go through the server once to become a diagram
  // again. State is adjusted while rendering, when the set-up changes, rather
  // than in an effect: there is nothing external to synchronise with.
  const [draft] = useState(loadDraft)
  const [initialisedFor, setInitialisedFor] = useState<string | null>(null)
  const restorable = Boolean(setup && draft && draft.setupId === setup.id && draft.umlt.trim())
  const { data: restored, isError: restoreFailed } = useQuery({
    queryKey: ['umlt-restore', setup?.id],
    queryFn: async () =>
      (
        await api.post<CheckResult>('/transform/check', {
          setup_job_id: setup?.id,
          umlt: draft?.umlt,
          name: resultName,
        })
      ).data,
    enabled: restorable,
    staleTime: Infinity,
    retry: false,
  })
  if (setup && initialisedFor !== setup.id) {
    if (!restorable || restoreFailed || restored?.syntax_error) {
      setInitialisedFor(setup.id)
      setMapping(emptyMapping(setup.source, setup.target))
    } else if (restored) {
      setInitialisedFor(setup.id)
      applyCheck(restored, true)
    }
  }

  // Every change of the diagram is checked, and the text follows from it.
  useEffect(() => {
    if (!mapping || textOnly || !setupJobId) return
    const handle = setTimeout(() => {
      runCheck({ mapping }, false).catch((err) => setError(errorMessage(err)))
    }, 300)
    return () => clearTimeout(handle)
  }, [mapping, textOnly, setupJobId, runCheck])

  useEffect(() => {
    if (setup && text.trim()) saveDraft({ setupId: setup.id, umlt: text })
  }, [setup, text])

  const loadExample = async (key: string | null) => {
    setExampleKey(key)
    const example = examples?.find((e) => e.key === key)
    if (!example) return
    setSourceModel({ upload_id: null, material_key: example.source_model })
    setTargetModel({ upload_id: null, material_key: example.target_model })
    setSourceData({ upload_id: null, material_key: example.source_data })
    setSrs(example.srs_code)
  }

  const loadExampleMapping = useMutation({
    mutationFn: async (key: string) =>
      (await api.get<{ umlt: string }>(`/transform/examples/${key}/mapping`)).data.umlt,
    onSuccess: async (umlt) => {
      setText(umlt)
      await runCheck({ umlt }, true)
    },
    onError: (err) => setError(errorMessage(err)),
  })

  // The example whose models this set-up was made from, if it has a mapping to offer.
  const offered = useMemo(
    () =>
      (examples ?? []).filter(
        (e) =>
          e.has_mapping &&
          setup &&
          e.source_model.replace(/\.ili$/, '') === setup.source.name &&
          e.target_model.replace(/\.ili$/, '') === setup.target.name,
      ),
    [examples, setup],
  )

  // ---- step 3: run --------------------------------------------------------
  const [transformJobId, setTransformJobId] = useState<string | null>(null)
  const [sent, setSent] = useState<{ request: string; reply: string; status: number } | null>(null)

  const transform = useMutation({
    mutationFn: async () => {
      if (!setup) throw new Error('no set-up')
      // Checked once more with the final name: what is sent is what was checked.
      const result = await runCheck(textOnly || textDirty ? { umlt: text } : { mapping: mapping ?? undefined }, textOnly || textDirty)
      if (!result || !result.ok || !result.do_transform) throw new Error(t.run.hasErrors)
      const reply = await serviceRequest(apiPath(setup.endpoint), { method: 'POST', body: result.do_transform })
      setSent({ request: result.do_transform, reply: reply.body, status: reply.status })
      if (reply.status !== 202 || !reply.jobId) throw new Error(t.run.refused)
      return reply.jobId
    },
    onSuccess: (jobId) => {
      setError(null)
      setTransformJobId(jobId)
      setStep(2)
    },
    onError: (err) => setError(err instanceof Error ? err.message : errorMessage(err)),
  })

  const { data: transformJob } = useQuery({
    queryKey: ['job', transformJobId],
    queryFn: async () => (await api.get<Job>(`/jobs/${transformJobId}`)).data,
    enabled: Boolean(transformJobId),
    refetchInterval: (query) => (TERMINAL.has(query.state.data?.status ?? '') ? false : 1500),
  })
  const { data: report } = useQuery({
    queryKey: ['umlt-report', transformJobId],
    queryFn: async () => (await api.get<TransformReport>(`/transform/results/${transformJobId}`)).data,
    enabled: Boolean(transformJobId) && transformJob?.status === 'succeeded',
    staleTime: Infinity,
  })

  // ------------------------------------------------------------------- view

  const counts = useMemo(
    () => Object.fromEntries((setup?.setup.source_counts ?? []).map((c) => [c.cls, c.objects])),
    [setup],
  )
  const hasRules = textOnly || (mapping?.actions.length ?? 0) > 0
  const diagnostics = check?.diagnostics ?? []
  // Before the first rule the checker can only say "no pin, no action" — true,
  // but it reads as a mistake to someone who has not started yet. A syntax
  // error in the text tab carries a line number and is still shown.
  const reported = hasRules ? diagnostics : diagnostics.filter((d) => d.line > 0)
  const errors = reported.filter((d) => d.severity === 'error')
  const warnings = reported.filter((d) => d.severity === 'warning')
  const summary = hasRules ? check?.coverage?.summary : undefined
  const canRun = Boolean(setup) && hasRules && check !== null && check.ok && !textDirty

  const chain = [
    { label: t.chain.sourceFile, tool: 'XTF / ITF' },
    { label: t.chain.processor, tool: 'ili2gpkg' },
    { label: t.chain.transformation, tool: 'UMLT', strong: true },
    { label: t.chain.processor, tool: 'ili2gpkg' },
    { label: t.chain.targetFile, tool: 'XTF · GML' },
    { label: t.chain.check, tool: 'ilivalidator' },
  ]

  return (
    <Stack>
      <Title order={2}>{t.title}</Title>
      <Text c="dimmed" size="sm">
        {t.intro}
      </Text>

      <FederalDataNotice />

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
        <Text size="xs" c="dimmed" ta="center" mt={4}>
          {t.chain.note}
        </Text>
      </Paper>

      {error && (
        <Alert color="red" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Stepper active={step} onStepClick={setStep} size="sm" allowNextStepsSelect={false}>
        <Stepper.Step label={t.steps.setup} description={t.steps.setupHint}>
          <Stack>
            <Card withBorder>
              <Stack>
                <Select
                  label={t.setup.example}
                  description={t.setup.exampleHint}
                  placeholder={t.setup.examplePlaceholder}
                  data={(examples ?? []).map((e) => ({ value: e.key, label: lang === 'de' ? e.title_de : e.title_en }))}
                  value={exampleKey}
                  onChange={(key) => void loadExample(key)}
                  clearable
                />
                {exampleKey && (
                  <Text size="sm" c="dimmed">
                    {(() => {
                      const e = examples?.find((x) => x.key === exampleKey)
                      return e ? (lang === 'de' ? e.description_de : e.description_en) : ''
                    })()}
                  </Text>
                )}
                <Box>
                  <Text size="sm" fw={600} mb={4}>
                    {t.setup.filesTitle}
                  </Text>
                  <List size="sm" spacing={2}>
                    <List.Item>{t.setup.filesSourceModel}</List.Item>
                    <List.Item>{t.setup.filesSourceData}</List.Item>
                    <List.Item>{t.setup.filesTargetModel}</List.Item>
                  </List>
                  <Text size="xs" c="dimmed" mt={4}>
                    {t.setup.filesRule}
                  </Text>
                </Box>
                <SimpleGrid cols={{ base: 1, md: 3 }}>
                  <FilePick
                    label={t.setup.sourceModel}
                    accept=".ili"
                    materials={models}
                    value={sourceModel}
                    onChange={setSourceModel}
                    uploadLabel={t.setup.uploadModel}
                    chooseLabel={t.setup.chooseCourseFile}
                  />
                  <FilePick
                    label={t.setup.sourceData}
                    accept=".xtf,.itf,.xml"
                    materials={transfers}
                    value={sourceData}
                    onChange={setSourceData}
                    uploadLabel={t.setup.uploadData}
                    chooseLabel={t.setup.chooseCourseFile}
                  />
                  <FilePick
                    label={t.setup.targetModel}
                    accept=".ili"
                    materials={models}
                    value={targetModel}
                    onChange={setTargetModel}
                    uploadLabel={t.setup.uploadModel}
                    chooseLabel={t.setup.chooseCourseFile}
                  />
                </SimpleGrid>
                <Group align="flex-end">
                  <NumberInput
                    label={t.setup.srs}
                    description={t.setup.srsHint}
                    value={srs}
                    onChange={(v) => setSrs(typeof v === 'number' ? v : 2056)}
                    min={1024}
                    max={999999}
                    allowDecimal={false}
                    w={260}
                  />
                  <Button
                    disabled={!chosen(sourceModel) || !chosen(targetModel) || !chosen(sourceData)}
                    loading={startSetup.isPending}
                    onClick={() => startSetup.mutate()}
                  >
                    {t.setup.run}
                  </Button>
                </Group>
              </Stack>
            </Card>

            {setupJobId && setupJob && !setupReady && (
              <Card withBorder>
                <JobPanel jobId={setupJobId} />
              </Card>
            )}

            {setup && (
              <Card withBorder>
                <Stack>
                  <Group justify="space-between">
                    <Title order={5}>
                      {setup.source.name} <IconArrowRight size={14} /> {setup.target.name}
                    </Title>
                    <Group gap="xs">
                      <ModelViewer
                        setupId={setup.id}
                        sourceName={setup.source.name}
                        targetName={setup.target.name}
                        t={t.viewer}
                      />
                      <Button rightSection={<IconArrowRight size={14} />} onClick={() => setStep(1)}>
                        {t.setup.next}
                      </Button>
                    </Group>
                  </Group>
                  <Verdict
                    verdict={setup.setup.source_validation}
                    title={t.report.sourceVerdict(setup.source.name)}
                    t={t}
                  />
                  <SimpleGrid cols={{ base: 1, md: 2 }}>
                    <Box>
                      <Text size="sm" fw={600} mb={4}>
                        {t.setup.loaded}
                      </Text>
                      <List size="sm" spacing={2}>
                        {setup.setup.source_counts.map((c) => (
                          <List.Item key={c.cls}>
                            {c.objects} × {c.name}
                          </List.Item>
                        ))}
                      </List>
                      <Text size="xs" c="dimmed" mt="xs">
                        {t.setup.compiled}
                      </Text>
                    </Box>
                    <WfsSketch
                      endpoint={`${setup.endpoint}/source/wfs`}
                      model={setup.source}
                      title={t.map.source(setup.source.name)}
                      t={t}
                    />
                  </SimpleGrid>
                </Stack>
              </Card>
            )}
          </Stack>
        </Stepper.Step>

        <Stepper.Step label={t.steps.mapping} description={t.steps.mappingHint}>
          {!setup ? (
            <Alert color="blue" variant="light">
              {t.mapping.needSetup}
            </Alert>
          ) : (
            <Stack>
              <Group justify="space-between" align="flex-end">
                <Group gap="xs">
                  {summary && (
                    <>
                      <Badge color={errors.length ? 'red' : 'teal'} variant="light">
                        {errors.length ? t.mapping.errors(errors.length) : t.mapping.noErrors}
                      </Badge>
                      {warnings.length > 0 && (
                        <Badge color="yellow" variant="light">
                          {t.mapping.warnings(warnings.length)}
                        </Badge>
                      )}
                      <Badge color={summary.target_mandatory_missing ? 'red' : 'gray'} variant="light">
                        {t.mapping.mandatoryMissing(summary.target_mandatory_missing)}
                      </Badge>
                      <Badge color="gray" variant="light">
                        {t.mapping.unread(summary.source_attributes_unread, summary.source_attributes)}
                      </Badge>
                    </>
                  )}
                </Group>
                <Group gap="xs" align="flex-end">
                  <ModelViewer
                    setupId={setup.id}
                    sourceName={setup.source.name}
                    targetName={setup.target.name}
                    t={t.viewer}
                    size="xs"
                  />
                  {offered.map((e) => (
                    <Button
                      key={e.key}
                      size="xs"
                      variant="default"
                      loading={loadExampleMapping.isPending}
                      onClick={() => loadExampleMapping.mutate(e.key)}
                    >
                      {e.solution || e.staff_only ? t.mapping.loadSolution : t.mapping.loadExample}
                    </Button>
                  ))}
                  <TextInput
                    size="xs"
                    label={t.run.name}
                    value={resultName}
                    onChange={(e) => setResultName(e.currentTarget.value.replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40))}
                    w={160}
                  />
                  <Button
                    leftSection={<IconPlayerPlay size={14} />}
                    disabled={!canRun}
                    loading={transform.isPending}
                    onClick={() => transform.mutate()}
                  >
                    {t.run.button}
                  </Button>
                </Group>
              </Group>

              <Tabs value={view} onChange={setView} keepMounted={false}>
                <Tabs.List>
                  <Tabs.Tab value="diagram" disabled={textOnly}>
                    {t.mapping.tabDiagram}
                  </Tabs.Tab>
                  <Tabs.Tab value="text">{t.mapping.tabText}</Tabs.Tab>
                  <Tabs.Tab value="xmi">{t.mapping.tabXmi}</Tabs.Tab>
                  <Tabs.Tab value="service">{t.mapping.tabService}</Tabs.Tab>
                  <Tabs.Tab value="functions">{t.mapping.tabFunctions}</Tabs.Tab>
                </Tabs.List>

                <Tabs.Panel value="diagram" pt="sm">
                  {textOnly ? (
                    <Alert color="blue">{t.mapping.textOnly}</Alert>
                  ) : mapping ? (
                    <Stack gap="xs">
                      <Accordion
                        variant="contained"
                        multiple
                        defaultValue={mapping.actions.length ? [] : ['how']}
                      >
                        <Accordion.Item value="how">
                          <Accordion.Control>
                            <Text size="sm" fw={600}>
                              {t.mapping.howTitle}
                            </Text>
                          </Accordion.Control>
                          <Accordion.Panel>
                            <List type="ordered" size="sm" spacing={4}>
                              {t.mapping.how.map((item, i) => (
                                <List.Item key={i}>{item}</List.Item>
                              ))}
                            </List>
                            <Text size="sm" fw={600} mt="sm" mb={4}>
                              {t.mapping.patternsTitle}
                            </Text>
                            <List size="sm" spacing={4}>
                              <List.Item>{t.mapping.patternArea}</List.Item>
                              <List.Item>{t.mapping.patternRole}</List.Item>
                            </List>
                          </Accordion.Panel>
                        </Accordion.Item>
                        <Accordion.Item value="views">
                          <Accordion.Control>
                            <Text size="sm" fw={600}>
                              {t.mapping.viewsTitle}
                            </Text>
                          </Accordion.Control>
                          <Accordion.Panel>
                            <List size="sm" spacing={4}>
                              {t.mapping.views.map((item, i) => (
                                <List.Item key={i}>{item}</List.Item>
                              ))}
                            </List>
                          </Accordion.Panel>
                        </Accordion.Item>
                      </Accordion>
                      {mapping.actions.length === 0 && (
                        <Alert color="blue" variant="light">
                          {t.mapping.emptyCanvas}
                        </Alert>
                      )}
                      <UmltCanvas
                        source={setup.source}
                        target={setup.target}
                        state={mapping}
                        onChange={setMapping}
                        diagnostics={diagnostics}
                        counts={counts}
                        onEditRule={setEditing}
                        t={t}
                      />
                    </Stack>
                  ) : null}
                </Tabs.Panel>

                <Tabs.Panel value="text" pt="sm">
                  <Stack gap="xs">
                    <Text size="sm" c="dimmed">
                      {t.mapping.textHint}
                    </Text>
                    <Textarea
                      aria-label={t.mapping.tabText}
                      value={text}
                      onChange={(e) => {
                        setText(e.currentTarget.value)
                        setTextDirty(true)
                      }}
                      autosize
                      minRows={16}
                      maxRows={34}
                      spellCheck={false}
                      styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 12.5 } }}
                    />
                    <Group>
                      <Button
                        size="xs"
                        disabled={!textDirty}
                        onClick={() => runCheck({ umlt: text }, true).catch((err) => setError(errorMessage(err)))}
                      >
                        {t.mapping.applyText}
                      </Button>
                      {textDirty && (
                        <Text size="xs" c="orange">
                          {t.mapping.textDirty}
                        </Text>
                      )}
                    </Group>
                  </Stack>
                </Tabs.Panel>

                <Tabs.Panel value="xmi" pt="sm">
                  <Text size="sm" c="dimmed" mb="xs">
                    {t.mapping.xmiHint}
                  </Text>
                  <Code block style={{ maxHeight: 520, overflow: 'auto', fontSize: 11.5 }}>
                    {check?.xmi ?? '—'}
                  </Code>
                </Tabs.Panel>

                <Tabs.Panel value="service" pt="sm">
                  <ServicePanel setup={setup} report={null} doTransform={check?.do_transform ?? null} t={t} />
                </Tabs.Panel>

                <Tabs.Panel value="functions" pt="sm">
                  <Text size="sm" c="dimmed" mb="xs">
                    {t.mapping.functionsHint}
                  </Text>
                  <Stack gap={6}>
                    {(functions ?? []).map((fn) => (
                      <Paper key={fn.name} withBorder p="xs" radius="md">
                        <Group gap="xs">
                          <Code>{fn.signature}</Code>
                          <Badge
                            size="xs"
                            variant="light"
                            color={fn.origin === 'literature' ? 'blue' : fn.origin === 'lecture' ? 'teal' : 'gray'}
                          >
                            {t.rule.origin[fn.origin]}
                          </Badge>
                        </Group>
                        <Text size="sm" mt={4}>
                          {lang === 'de' ? fn.doc_de : fn.doc_en}
                        </Text>
                      </Paper>
                    ))}
                  </Stack>
                </Tabs.Panel>
              </Tabs>

              {errors.length + warnings.length > 0 && (
                <Card withBorder>
                  <Title order={6} mb={6}>
                    {t.mapping.diagnostics}
                  </Title>
                  <Stack gap={4}>
                    {[...errors, ...warnings].slice(0, 30).map((d, i) => (
                      <Text component="div" key={i} size="sm">
                        <Badge size="xs" mr={6} variant="light" color={d.severity === 'error' ? 'red' : 'yellow'}>
                          {d.severity === 'error' ? t.mapping.error : t.mapping.warning}
                        </Badge>
                        {(d.action || d.target || d.line > 0) && (
                          <Text span ff="monospace" size="xs" mr={6}>
                            {[d.action, d.target, d.line > 0 && !d.action ? `${t.mapping.line} ${d.line}` : null]
                              .filter(Boolean)
                              .join(' · ')}
                          </Text>
                        )}
                        {d.message}
                      </Text>
                    ))}
                  </Stack>
                </Card>
              )}
            </Stack>
          )}
        </Stepper.Step>

        <Stepper.Step label={t.steps.result} description={t.steps.resultHint}>
          {!transformJobId || !setup ? (
            <Alert color="blue" variant="light">
              {t.run.nothingYet}
            </Alert>
          ) : (
            <Stack>
              {sent && (
                <Text size="sm" c="dimmed">
                  {t.run.sent(sent.status)}
                </Text>
              )}
              {report ? (
                <TransformResult report={report} setup={setup} doTransform={sent?.request ?? null} t={t} />
              ) : null}
              <Card withBorder>
                <Text size="sm" fw={600} mb="xs">
                  {t.run.log}
                </Text>
                <JobPanel jobId={transformJobId} />
              </Card>
              <Group>
                <Button variant="default" onClick={() => setStep(1)}>
                  {t.run.back}
                </Button>
              </Group>
            </Stack>
          )}
        </Stepper.Step>
      </Stepper>

      {editing && setup && mapping && (
        <UmltRuleEditor
          key={`${editing.action}:${editing.pin}:${editing.attribute?.name ?? editing.role?.name}`}
          rule={editing}
          source={setup.source}
          state={mapping}
          functions={functions ?? []}
          diagnostics={diagnostics}
          lang={lang}
          t={t}
          onSave={(next) => {
            setMapping(next)
            setEditing(null)
          }}
          onClose={() => setEditing(null)}
        />
      )}
    </Stack>
  )
}
