import {
  Alert,
  Button,
  Card,
  FileInput,
  Group,
  Select,
  Stack,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { JobPanel } from '../components/job-panel'
import { LocalCommandPreview } from '../components/local-command'
import {
  api,
  errorMessage,
  formatBytes,
  type Job,
  type OutputFormat,
  type SeatCredentials,
  type Upload,
} from '../lib/api'
import { useI18n } from '../state/language-context'

/** ogr2ogr conversion: upload a file, pick a target format, watch the job. */
export function ConvertPage() {
  const { t } = useI18n()
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [uploadId, setUploadId] = useState<string | null>(null)
  const [format, setFormat] = useState<string>('GPKG')
  const [outputName, setOutputName] = useState('converted')
  const [targetSrs, setTargetSrs] = useState<string>('')
  const [targetSchema, setTargetSchema] = useState<string | null>(null)
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { data: formats } = useQuery({
    queryKey: ['formats'],
    queryFn: async () => (await api.get<OutputFormat[]>('/formats')).data,
  })
  const { data: uploads } = useQuery({
    queryKey: ['uploads'],
    queryFn: async () => (await api.get<Upload[]>('/uploads')).data,
  })
  const { data: seats } = useQuery({
    queryKey: ['seats', 'mine'],
    queryFn: async () => (await api.get<SeatCredentials[]>('/seats/mine')).data,
  })

  const schemas = seats?.[0]?.schemas ?? []

  const upload = useMutation({
    mutationFn: async (f: File) => {
      const form = new FormData()
      form.append('file', f)
      return (await api.post<Upload>('/uploads', form)).data
    },
    onSuccess: (data) => {
      setUploadId(data.id)
      setError(null)
      void queryClient.invalidateQueries({ queryKey: ['uploads'] })
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const convert = useMutation({
    mutationFn: async () =>
      (
        await api.post<Job>('/jobs/ogr2ogr', {
          upload_id: uploadId,
          output_format: format,
          output_name: outputName,
          target_srs: targetSrs || null,
          to_postgis_schema: format === 'PostgreSQL' ? targetSchema : null,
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
      <Title order={2}>{t.convert.title}</Title>
      <Text c="dimmed" size="sm">
        {t.convert.intro}
      </Text>

      <Card withBorder>
        <Stack>
          <Group align="flex-end">
            <FileInput
              label={t.convert.file}
              placeholder={t.common.chooseFile}
              value={file}
              // Uploading starts as soon as a file is chosen. The earlier version
              // waited for a separate click, so choosing a file and pressing
              // "Konvertieren" — the obvious thing to do — left the button
              // disabled with nothing to explain why.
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
              label={t.convert.previousUpload}
              data={uploads.map((u) => ({
                value: u.id,
                label: `${u.original_name} (${formatBytes(u.size_bytes)})`,
              }))}
              value={uploadId}
              onChange={setUploadId}
              clearable
              searchable
            />
          )}
        </Stack>
      </Card>

      <Card withBorder>
        <Stack>
          <Group grow align="flex-start">
            <Select
              label={t.convert.targetFormat}
              data={(formats ?? []).map((f) => ({
                value: f.code,
                label: t.convert.formatLabels[f.code] ?? f.label,
              }))}
              value={format}
              onChange={(v) => setFormat(v ?? 'GPKG')}
            />
            {format === 'PostgreSQL' ? (
              <Select
                label={t.common.targetSchema}
                data={schemas}
                value={targetSchema}
                onChange={setTargetSchema}
                placeholder={schemas.length ? t.common.chooseSchema : t.common.claimSeatFirst}
              />
            ) : (
              <TextInput
                label={t.convert.fileName}
                value={outputName}
                onChange={(e) => setOutputName(e.currentTarget.value)}
              />
            )}
            <TextInput
              label={t.convert.targetCrs}
              placeholder="EPSG:2056"
              value={targetSrs}
              onChange={(e) => setTargetSrs(e.currentTarget.value)}
            />
          </Group>

          <Group>
            <Button
              disabled={!uploadId || (format === 'PostgreSQL' && !targetSchema)}
              loading={convert.isPending}
              onClick={() => convert.mutate()}
            >
              {t.convert.run}
            </Button>
          </Group>

          {/* A disabled button with no reason given is the worst of both worlds —
              say what is missing. */}
          {!uploadId && (
            <Alert color="blue" variant="light">
              {t.convert.needFile}
            </Alert>
          )}
          {uploadId && format === 'PostgreSQL' && !targetSchema && (
            <Alert color="blue" variant="light">
              {t.convert.needSchema}
            </Alert>
          )}

          {error && <Alert color="red">{error}</Alert>}
        </Stack>
      </Card>

      {/* The command behind the form, following every change — what the button
          does here, a participant can do on their own machine. */}
      <Card withBorder>
        <LocalCommandPreview
          kind="ogr2ogr"
          params={{
            upload_id: uploadId ?? '',
            output_format: format,
            output_name: outputName,
            target_srs: targetSrs || null,
            to_postgis_schema: format === 'PostgreSQL' ? targetSchema : null,
          }}
          fileName={file?.name}
        />
      </Card>

      {jobId && (
        <Card withBorder>
          <JobPanel jobId={jobId} />
        </Card>
      )}
    </Stack>
  )
}
