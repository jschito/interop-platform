import {
  Accordion,
  Alert,
  Badge,
  Button,
  Card,
  Code,
  Collapse,
  FileInput,
  Group,
  Loader,
  Paper,
  Select,
  SimpleGrid,
  Stack,
  Table,
  Text,
  TextInput,
  ThemeIcon,
  Title,
} from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { IconAlertTriangle, IconCircleCheck, IconCircleX, IconInfoCircle } from '@tabler/icons-react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { FederalDataNotice } from '../components/federal-data'
import { HintText } from '../components/hint-text'
import {
  api,
  errorMessage,
  formatBytes,
  type Job,
  type Material,
  type Upload,
  type ValidationGroup,
  type ValidationOverviewRow,
  type ValidationReport,
  type ValidationSummary,
} from '../lib/api'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])

const SEVERITY_COLOR: Record<string, string> = {
  error: 'red',
  warning: 'yellow',
  info: 'blue',
}

/**
 * INTERLIS validation: upload a transfer file, read a report grouped by kind of
 * problem, fix, repeat. The loop is the exercise, so the page is built around
 * repeating it — the history stays visible and re-validating is one click.
 */
export function ValidatePage() {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const { t, locale } = useI18n()
  // The overview of everybody's validations; alone, there is nobody else.
  const isStaff = user?.mode !== 'local' && (user?.role === 'admin' || user?.role === 'instructor')
  const [file, setFile] = useState<File | null>(null)
  const [uploadId, setUploadId] = useState<string | null>(null)
  const [materialKey, setMaterialKey] = useState<string | null>(null)
  const [models, setModels] = useState('')
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { data: uploads } = useQuery({
    queryKey: ['uploads'],
    queryFn: async () => (await api.get<Upload[]>('/uploads')).data,
  })
  const { data: materials } = useQuery({
    queryKey: ['materials'],
    queryFn: async () => (await api.get<Material[]>('/materials')).data,
  })
  const { data: history } = useQuery({
    queryKey: ['validation', 'mine'],
    queryFn: async () => (await api.get<ValidationSummary[]>('/validation')).data,
  })

  const transferFiles = (materials ?? []).filter((m) => m.kind === 'xtf' || m.kind === 'xml')

  const upload = useMutation({
    mutationFn: async (f: File) => {
      const form = new FormData()
      form.append('file', f)
      return (await api.post<Upload>('/uploads', form)).data
    },
    onSuccess: (data) => {
      setUploadId(data.id)
      setMaterialKey(null)
      setError(null)
      void queryClient.invalidateQueries({ queryKey: ['uploads'] })
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const validate = useMutation({
    mutationFn: async () =>
      (
        await api.post<Job>('/jobs/ilivalidator', {
          upload_id: uploadId,
          material_key: uploadId ? null : materialKey,
          models: models.trim() || null,
        })
      ).data,
    onSuccess: (job) => {
      setJobId(job.id)
      setError(null)
      void queryClient.invalidateQueries({ queryKey: ['validation', 'mine'] })
    },
    onError: (err) => setError(errorMessage(err)),
  })

  return (
    <Stack>
      <Title order={2}>{t.validate.title}</Title>
      <Text c="dimmed" size="sm">
        {t.validate.intro}
      </Text>

      <FederalDataNotice />

      <Card withBorder>
        <Stack>
          <Group align="flex-end">
            <FileInput
              label={t.validate.file}
              placeholder={t.common.chooseFile}
              accept=".xtf,.itf,.xml"
              value={file}
              // Upload immediately on selection — see convert-page.tsx for why a
              // separate click was the wrong design.
              onChange={(f) => {
                setFile(f)
                if (f) upload.mutate(f)
              }}
              style={{ flex: 1 }}
            />
            <Button
              disabled={!file || upload.isPending}
              loading={upload.isPending}
              variant="default"
              onClick={() => file && upload.mutate(file)}
            >
              {t.common.reupload}
            </Button>
          </Group>

          {upload.isPending && (
            <Text size="sm" c="dimmed">
              {t.common.uploading}
            </Text>
          )}

          {uploads && uploads.length > 0 && (
            <Select
              label={t.validate.previousUpload}
              data={uploads.map((u) => ({
                value: u.id,
                label: `${u.original_name} (${formatBytes(u.size_bytes)})`,
              }))}
              value={uploadId}
              onChange={(v) => {
                setUploadId(v)
                if (v) setMaterialKey(null)
              }}
              clearable
              searchable
            />
          )}

          <Select
            label={t.validate.material}
            description={t.validate.materialDescription}
            data={transferFiles.map((m) => ({ value: m.key, label: m.name }))}
            value={materialKey}
            onChange={(v) => {
              setMaterialKey(v)
              if (v) setUploadId(null)
            }}
            clearable
            searchable
          />

          <TextInput
            label={t.validate.forceModel}
            description={t.validate.forceModelDescription}
            placeholder={t.validate.forceModelExample}
            value={models}
            onChange={(e) => setModels(e.currentTarget.value)}
          />

          <Group>
            <Button
              disabled={!uploadId && !materialKey}
              loading={validate.isPending}
              onClick={() => validate.mutate()}
            >
              {t.validate.run}
            </Button>
          </Group>

          {!uploadId && !materialKey && (
            <Alert color="blue" variant="light">
              <HintText>{t.validate.needSource}</HintText>
            </Alert>
          )}

          {error && <Alert color="red">{error}</Alert>}
        </Stack>
      </Card>

      {jobId && <ValidationResult jobId={jobId} />}

      {history && history.length > 0 && (
        <Card withBorder>
          <Title order={4} mb="sm">
            {t.validate.history}
          </Title>
          <Table highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t.validate.colFile}</Table.Th>
                <Table.Th>{t.validate.colResult}</Table.Th>
                <Table.Th>{t.validate.colErrors}</Table.Th>
                <Table.Th>{t.validate.colWarnings}</Table.Th>
                <Table.Th>{t.validate.colTime}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {history.map((h) => (
                <Table.Tr
                  key={h.job_id}
                  style={{ cursor: 'pointer' }}
                  onClick={() => setJobId(h.job_id)}
                >
                  <Table.Td>{h.file_name}</Table.Td>
                  <Table.Td>
                    <VerdictBadge summary={h} />
                  </Table.Td>
                  <Table.Td>{h.error_count}</Table.Td>
                  <Table.Td>{h.warning_count}</Table.Td>
                  <Table.Td>{new Date(h.created_at).toLocaleString(locale)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Card>
      )}

      {isStaff && <InstructorOverview onOpen={setJobId} />}
    </Stack>
  )
}

/** Latest validation per participant — the "who is ready" view during class. */
function InstructorOverview({ onOpen }: { onOpen: (jobId: string) => void }) {
  const { t, locale } = useI18n()
  const { data: rows } = useQuery({
    queryKey: ['validation', 'overview'],
    queryFn: async () =>
      (await api.get<ValidationOverviewRow[]>('/admin/validation/overview')).data,
    refetchInterval: 30_000,
  })

  if (!rows) return null

  return (
    <Card withBorder>
      <Title order={4} mb="xs">
        {t.validate.overviewTitle}
      </Title>
      <Text size="sm" c="dimmed" mb="sm">
        {t.validate.overviewHint}
      </Text>
      {rows.length === 0 ? (
        <Text size="sm" c="dimmed">
          {t.validate.overviewEmpty}
        </Text>
      ) : (
        <Table highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>{t.validate.colSeat}</Table.Th>
              <Table.Th>{t.validate.colPerson}</Table.Th>
              <Table.Th>{t.validate.colFile}</Table.Th>
              <Table.Th>{t.validate.colResult}</Table.Th>
              <Table.Th>{t.validate.colErrors}</Table.Th>
              <Table.Th>{t.validate.colTime}</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((r) => (
              <Table.Tr
                key={r.job_id}
                style={{ cursor: 'pointer' }}
                onClick={() => onOpen(r.job_id)}
              >
                <Table.Td>{r.db_role ?? '—'}</Table.Td>
                <Table.Td>{r.display_name || r.email}</Table.Td>
                <Table.Td>{r.file_name}</Table.Td>
                <Table.Td>
                  {!TERMINAL.has(r.status) ? (
                    <Badge color="gray">{t.jobs.status[r.status] ?? r.status}</Badge>
                  ) : r.status === 'failed' ? (
                    <Badge color="orange">{t.validate.notRun}</Badge>
                  ) : r.ok ? (
                    <Badge color="teal">{t.validate.valid}</Badge>
                  ) : (
                    <Badge color="red">{t.validate.invalid}</Badge>
                  )}
                </Table.Td>
                <Table.Td>{r.error_count}</Table.Td>
                <Table.Td>{new Date(r.created_at).toLocaleString(locale)}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      )}
    </Card>
  )
}

function VerdictBadge({ summary }: { summary: ValidationSummary }) {
  const { t } = useI18n()
  if (!TERMINAL.has(summary.status))
    return <Badge color="gray">{t.jobs.status[summary.status] ?? summary.status}</Badge>
  if (summary.status === 'failed') return <Badge color="orange">{t.validate.notRun}</Badge>
  return summary.ok ? (
    <Badge color="teal">{t.validate.valid}</Badge>
  ) : (
    <Badge color="red">{t.validate.invalid}</Badge>
  )
}

/** The report itself: verdict, counts, and the findings grouped by kind. */
function ValidationResult({ jobId }: { jobId: string }) {
  const { t } = useI18n()
  const [rawOpen, { toggle: toggleRaw }] = useDisclosure(false)

  const { data: report } = useQuery({
    queryKey: ['validation', jobId],
    queryFn: async () => (await api.get<ValidationReport>(`/validation/${jobId}`)).data,
    // Stops as soon as the worker is done, so an open report makes no requests.
    refetchInterval: (query) =>
      TERMINAL.has(query.state.data?.summary.status ?? '') ? false : 1500,
  })

  const { data: raw } = useQuery({
    queryKey: ['validation', jobId, 'log'],
    queryFn: async () => (await api.get<{ log: string }>(`/validation/${jobId}/log`)).data,
    enabled: rawOpen,
  })

  if (!report) {
    return (
      <Card withBorder>
        <Group>
          <Loader size="sm" />
          <Text size="sm">{t.validate.running}</Text>
        </Group>
      </Card>
    )
  }

  const { summary, groups } = report

  if (!TERMINAL.has(summary.status)) {
    return (
      <Card withBorder>
        <Group>
          <Loader size="sm" />
          <Text size="sm">
            {summary.status === 'queued' ? t.validate.queued : t.validate.toolRunning}
          </Text>
        </Group>
      </Card>
    )
  }

  if (summary.status === 'failed') {
    return (
      <Alert color="orange" title={t.validate.failedTitle}>
        {t.validate.failedText}
        <Button variant="subtle" size="xs" mt="xs" onClick={toggleRaw}>
          {rawOpen ? t.validate.hideRaw : t.validate.showRaw}
        </Button>
        <Collapse expanded={rawOpen}>
          <RawLog text={raw?.log} />
        </Collapse>
      </Alert>
    )
  }

  return (
    <Stack>
      <Card withBorder>
        <Group justify="space-between" align="flex-start">
          <Group>
            <ThemeIcon size="xl" radius="xl" color={summary.ok ? 'teal' : 'red'} variant="light">
              {summary.ok ? <IconCircleCheck size={28} /> : <IconCircleX size={28} />}
            </ThemeIcon>
            <div>
              <Title order={3}>
                {summary.ok ? t.validate.conform : t.validate.notConform}
              </Title>
              <Text size="sm" c="dimmed">
                {summary.file_name}
                {summary.model_names.length > 0 &&
                  ` · ${t.validate.model} ${summary.model_names.join(', ')}`}
                {summary.tool_version && ` · ilivalidator ${summary.tool_version}`}
              </Text>
            </div>
          </Group>
        </Group>

        <SimpleGrid cols={{ base: 3 }} mt="md">
          <CountTile label={t.validate.errors} value={summary.error_count} color="red" />
          <CountTile label={t.validate.warnings} value={summary.warning_count} color="yellow" />
          <CountTile label={t.validate.infos} value={summary.info_count} color="blue" />
        </SimpleGrid>

        <Button variant="subtle" size="xs" mt="sm" onClick={toggleRaw}>
          {rawOpen ? t.validate.hideRaw : t.validate.showRaw}
        </Button>
        <Collapse expanded={rawOpen}>
          <RawLog text={raw?.log} />
        </Collapse>
      </Card>

      {groups.length === 0 ? (
        <Alert color="teal" icon={<IconCircleCheck size={18} />}>
          {t.validate.noFindings}
        </Alert>
      ) : (
        <Accordion variant="separated" defaultValue={groups[0]?.group_key}>
          {groups.map((group) => (
            <GroupItem key={`${group.severity}:${group.group_key}`} group={group} />
          ))}
        </Accordion>
      )}
    </Stack>
  )
}

function CountTile({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <Paper withBorder p="sm" radius="md">
      <Text size="xs" c="dimmed" tt="uppercase">
        {label}
      </Text>
      <Text fz={28} fw={700} c={value > 0 ? color : undefined}>
        {value}
      </Text>
    </Paper>
  )
}

/**
 * One kind of problem. The count sits in the header because "the same mistake
 * 200 times" is one thing to fix, not 200 — which is the point the grouping is
 * there to make.
 */
function GroupItem({ group }: { group: ValidationGroup }) {
  const { t } = useI18n()
  const color = SEVERITY_COLOR[group.severity] ?? 'blue'
  const label = t.validate.severity[group.severity] ?? t.validate.severity.info
  return (
    <Accordion.Item value={group.group_key}>
      <Accordion.Control
        icon={
          <ThemeIcon size="sm" color={color} variant="light">
            {group.severity === 'error' ? (
              <IconCircleX size={14} />
            ) : group.severity === 'warning' ? (
              <IconAlertTriangle size={14} />
            ) : (
              <IconInfoCircle size={14} />
            )}
          </ThemeIcon>
        }
      >
        <Group gap="sm" wrap="nowrap">
          <Badge color={color} variant="light">
            {group.count}× {label}
          </Badge>
          <Text size="sm" style={{ flex: 1 }}>
            {group.hint_title || group.sample_message}
          </Text>
        </Group>
      </Accordion.Control>
      <Accordion.Panel>
        <Stack gap="sm">
          {group.hint_md && (
            <Alert color="blue" variant="light" title={group.hint_title || t.validate.explanation}>
              <HintText>{group.hint_md}</HintText>
            </Alert>
          )}

          <Table striped withTableBorder fz="xs">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t.validate.colLine}</Table.Th>
                <Table.Th>{t.validate.colClass}</Table.Th>
                <Table.Th>{t.validate.colObject}</Table.Th>
                <Table.Th>{t.validate.colMessage}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {group.findings.map((f) => (
                <Table.Tr key={f.seq}>
                  <Table.Td>{f.line_no ?? '—'}</Table.Td>
                  <Table.Td>{f.class_name ?? '—'}</Table.Td>
                  <Table.Td>{f.object_tid ?? '—'}</Table.Td>
                  <Table.Td>{f.message}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>

          {group.count > group.findings.length && (
            <Text size="xs" c="dimmed">
              {t.validate.moreOccurrences(group.count - group.findings.length)}
            </Text>
          )}
        </Stack>
      </Accordion.Panel>
    </Accordion.Item>
  )
}

function RawLog({ text }: { text?: string }) {
  return (
    <Code
      block
      mt="sm"
      style={{ maxHeight: 320, overflow: 'auto', fontSize: 11 }}
    >
      {text ?? '…'}
    </Code>
  )
}
