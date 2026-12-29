import { Alert, Anchor, Badge, Button, Card, FileButton, Group, Stack, Text, Title } from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'

import { federalFor } from '../i18n/federal'
import { api, errorMessage, type FederalDataset, type Job, type Upload } from '../lib/api'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'
import { JobPanel } from './job-panel'

function useFederalData() {
  return useQuery({
    queryKey: ['federal-data'],
    queryFn: async () => (await api.get<FederalDataset[]>('/federal-data')).data,
    // Only while something is being downloaded; an idle page asks once.
    refetchInterval: (query) => (query.state.data?.some((d) => d.running_job) ? 2000 : false),
  })
}

/** Staff: load or renew the two federal inventories (page «Courses»). */
export function FederalDataCard() {
  const { lang } = useI18n()
  const t = federalFor(lang)
  const { data } = useFederalData()
  return (
    <Card withBorder>
      <Stack>
        <div>
          <Title order={4}>{t.title}</Title>
          <Text size="sm" c="dimmed">
            {t.intro}
          </Text>
        </div>
        {(data ?? []).map((dataset) => (
          <DatasetRow key={dataset.key} dataset={dataset} />
        ))}
        <Text size="xs" c="dimmed">
          {t.uploadHint} {t.graph}
        </Text>
      </Stack>
    </Card>
  )
}

function DatasetRow({ dataset }: { dataset: FederalDataset }) {
  const { lang } = useI18n()
  const t = federalFor(lang)
  const queryClient = useQueryClient()
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const { installed, running_job: running } = dataset
  const day = (iso: string) => new Date(iso).toLocaleDateString(lang === 'de' ? 'de-CH' : 'en-GB')

  const install = useMutation({
    mutationFn: async (zip: File | null) => {
      let upload_id: string | null = null
      if (zip) {
        const form = new FormData()
        form.append('file', zip)
        upload_id = (await api.post<Upload>('/uploads', form)).data.id
      }
      return (await api.post<Job>(`/admin/federal-data/${dataset.key}`, { upload_id })).data
    },
    onSuccess: (job) => {
      setJobId(job.id)
      setError(null)
      void queryClient.invalidateQueries({ queryKey: ['federal-data'] })
    },
    onError: (err) => setError(errorMessage(err)),
  })

  // The new files belong in every file list as soon as they are there.
  const installedAt = installed?.installed_at
  useEffect(() => {
    void queryClient.invalidateQueries({ queryKey: ['materials'] })
  }, [installedAt, queryClient])

  const start = (zip: File | null) => {
    if (!installed || window.confirm(t.confirmUpdate)) install.mutate(zip)
  }

  const facts: string[] = []
  if (installed?.installed_at) {
    facts.push(installed.published_at ? t.release(day(installed.published_at)) : t.uploaded)
    facts.push(t.installedOn(day(installed.installed_at)))
    const errors = installed.validation_errors
    if (errors != null) facts.push(errors ? t.errors(errors) : t.noErrors)
  }
  const busy = install.isPending || Boolean(running)

  return (
    <Stack gap="xs">
      <Group justify="space-between" align="flex-start">
        <div style={{ flex: '1 1 320px' }}>
          <Group gap="xs">
            <Text fw={600}>{lang === 'de' ? dataset.title_de : dataset.title_en}</Text>
            <Badge color={installed ? 'teal' : 'orange'} variant="light">
              {installed ? t.ready : t.missing}
            </Badge>
          </Group>
          {installed && (
            <Text size="sm">
              {facts.length ? facts.join(' · ') : t.byHand}
              {installed.inventory_file && ` · ${installed.inventory_file}`}
            </Text>
          )}
          <Text size="sm" c="dimmed">
            © {lang === 'de' ? dataset.owner_de : dataset.owner_en}. {t.termsBefore}{' '}
            <Anchor href={dataset.terms_url} target="_blank" rel="noreferrer" size="sm">
              {t.termsLink}
            </Anchor>{' '}
            {t.termsAfter} {dataset.key === 'isos' && t.isosCommercial}
          </Text>
        </div>
        <Group gap="xs">
          <Button
            size="xs"
            variant={installed ? 'light' : 'filled'}
            loading={busy}
            onClick={() => start(null)}
          >
            {installed ? t.update : t.download}
          </Button>
          <FileButton accept=".zip" onChange={(file) => file && start(file)}>
            {(props) => (
              <Button {...props} size="xs" variant="subtle" disabled={busy}>
                {t.upload}
              </Button>
            )}
          </FileButton>
        </Group>
      </Group>
      {error && <Alert color="red">{error}</Alert>}
      {jobId && <JobPanel jobId={jobId} />}
    </Stack>
  )
}

/** Everybody: says so when a page offers exercises whose data is not there yet. */
export function FederalDataNotice() {
  const { lang } = useI18n()
  const t = federalFor(lang)
  const { user } = useAuth()
  const { data } = useFederalData()
  const missing = (data ?? []).filter((d) => !d.installed)
  if (!missing.length) return null
  const isStaff = user?.role === 'admin' || user?.role === 'instructor'
  return (
    <Alert color="orange" title={t.noticeTitle}>
      {t.notice(missing.map((d) => (lang === 'de' ? d.title_de : d.title_en)).join(', '))}{' '}
      {isStaff ? (
        <Anchor component={Link} to="/app/kurse" size="sm">
          {t.noticeStaff}
        </Anchor>
      ) : (
        t.noticeStudent
      )}
    </Alert>
  )
}
