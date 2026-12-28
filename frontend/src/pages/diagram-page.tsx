import {
  Alert,
  Button,
  Card,
  Collapse,
  Code,
  FileInput,
  Group,
  Select,
  Stack,
  Text,
  TextInput,
  Title,
  useComputedColorScheme,
} from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { extractMermaid, MermaidDiagram } from '../components/mermaid-diagram'
import { JobPanel } from '../components/job-panel'
import { api, errorMessage, type Job, type Material, type Upload } from '../lib/api'
import { exportDiagram, initializeForDisplay, type ExportFormat } from '../lib/diagram-export'
import { useI18n } from '../state/language-context'

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])

/**
 * Model → UML diagram (Exercise Series B / O). Pick or upload an INTERLIS model,
 * the worker compiles it with ili2c and draws it with ili2py, and the mermaid
 * result renders here.
 */
export function DiagramPage() {
  const { t } = useI18n()
  const [file, setFile] = useState<File | null>(null)
  const [uploadId, setUploadId] = useState<string | null>(null)
  const [materialKey, setMaterialKey] = useState<string | null>(null)
  const [models, setModels] = useState('')
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { data: materials } = useQuery({
    queryKey: ['materials'],
    queryFn: async () => (await api.get<Material[]>('/materials')).data,
  })
  const modelFiles = (materials ?? []).filter((m) => m.kind === 'ili')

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
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const run = useMutation({
    mutationFn: async () =>
      (
        await api.post<Job>('/jobs/ili2py/diagram', {
          upload_id: uploadId,
          material_key: uploadId ? null : materialKey,
          models: models.trim() || null,
        })
      ).data,
    onSuccess: (job) => {
      setJobId(job.id)
      setError(null)
    },
    onError: (err) => setError(errorMessage(err)),
  })

  return (
    <Stack>
      <Title order={2}>{t.diagram.title}</Title>
      <Text c="dimmed" size="sm">
        {t.diagram.intro}
      </Text>

      <Card withBorder>
        <Stack>
          <Group align="flex-end">
            <FileInput
              label={t.diagram.upload}
              placeholder={t.common.chooseFile}
              accept=".ili"
              value={file}
              onChange={(f) => {
                setFile(f)
                if (f) upload.mutate(f)
              }}
              style={{ flex: 1 }}
            />
          </Group>
          {upload.isPending && (
            <Text size="sm" c="dimmed">
              {t.common.uploading}
            </Text>
          )}

          <Select
            label={t.diagram.material}
            data={modelFiles.map((m) => ({ value: m.key, label: m.name }))}
            value={materialKey}
            onChange={(v) => {
              setMaterialKey(v)
              if (v) {
                setUploadId(null)
                setFile(null)
              }
            }}
            clearable
            searchable
          />

          <TextInput
            label={t.diagram.modelsFilter}
            description={t.diagram.modelsFilterHint}
            placeholder="Ilitown"
            value={models}
            onChange={(e) => setModels(e.currentTarget.value)}
          />

          <Group>
            <Button
              disabled={!uploadId && !materialKey}
              loading={run.isPending}
              onClick={() => run.mutate()}
            >
              {t.diagram.run}
            </Button>
          </Group>

          {!uploadId && !materialKey && (
            <Alert color="blue" variant="light">
              {t.diagram.empty}
            </Alert>
          )}
          {error && <Alert color="red">{error}</Alert>}
        </Stack>
      </Card>

      {jobId && <DiagramResult jobId={jobId} />}
    </Stack>
  )
}

function DiagramResult({ jobId }: { jobId: string }) {
  const { t } = useI18n()
  const [sourceOpen, { toggle: toggleSource }] = useDisclosure(false)
  const [mermaidCode, setMermaidCode] = useState<string | null>(null)
  const scheme = useComputedColorScheme('light')
  const [exporting, setExporting] = useState<ExportFormat | null>(null)
  const [exportError, setExportError] = useState<string | null>(null)

  const runExport = async (format: ExportFormat) => {
    if (!mermaidCode) return
    setExporting(format)
    setExportError(null)
    try {
      await exportDiagram(mermaidCode, format, 'model-diagram', () => initializeForDisplay(scheme))
    } catch (err) {
      setExportError(`${t.diagram.exportFailed} ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setExporting(null)
    }
  }

  const { data: job } = useQuery({
    queryKey: ['job', jobId],
    queryFn: async () => (await api.get<Job>(`/jobs/${jobId}`)).data,
    refetchInterval: (query) => (TERMINAL.has(query.state.data?.status ?? '') ? false : 1500),
  })

  const succeeded = job?.status === 'succeeded'

  // Once the job is done, fetch the mermaid file the worker stored as output.
  useEffect(() => {
    if (!succeeded) return
    let cancelled = false
    api
      .get<string>(`/jobs/${jobId}/output`, { responseType: 'text' })
      .then((r) => {
        if (!cancelled) setMermaidCode(extractMermaid(r.data))
      })
      .catch(() => undefined)
    return () => {
      cancelled = true
    }
  }, [succeeded, jobId])

  return (
    <Stack>
      {succeeded && mermaidCode && (
        <Card withBorder>
          <MermaidDiagram code={mermaidCode} />
          <Group mt="sm" gap="xs">
            <Button
              size="xs"
              variant="default"
              component="a"
              href={`/api/v1/jobs/${jobId}/output`}
              download
            >
              {t.diagram.download}
            </Button>
            {(['svg', 'png', 'pdf'] as const).map((format) => (
              <Button
                key={format}
                size="xs"
                variant="default"
                loading={exporting === format}
                disabled={exporting !== null && exporting !== format}
                onClick={() => void runExport(format)}
              >
                {t.diagram.exportAs(format.toUpperCase())}
              </Button>
            ))}
            <Button size="xs" variant="subtle" onClick={toggleSource}>
              {sourceOpen ? t.diagram.hideSource : t.diagram.showSource}
            </Button>
          </Group>
          {exportError && (
            <Text size="sm" c="red" mt="xs">
              {exportError}
            </Text>
          )}
          <Text size="xs" c="dimmed" mt={4}>
            {t.diagram.exportHint}
          </Text>
          <Collapse expanded={sourceOpen}>
            <Code block mt="sm" style={{ maxHeight: 300, overflow: 'auto', fontSize: 12 }}>
              {mermaidCode}
            </Code>
          </Collapse>
        </Card>
      )}

      <Card withBorder>
        <JobPanel jobId={jobId} />
      </Card>
    </Stack>
  )
}
