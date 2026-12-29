import { Alert, Button, Card, Group, SimpleGrid, Stack, Text, Title } from '@mantine/core'
import {
  IconCloudDownload,
  IconDatabase,
  IconDownload,
  IconFileImport,
  IconMap2,
  IconTransform,
} from '@tabler/icons-react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'

import { SeatCredentialsCard } from '../components/seat-credentials'
import type { Messages } from '../i18n'
import { api, type Job, type SeatCredentials } from '../lib/api'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'

const STEPS: { icon: typeof IconDatabase; to: string; key: keyof Messages['overview']['steps'] }[] = [
  { icon: IconDatabase, to: '/app/zugang', key: 'seat' },
  { icon: IconFileImport, to: '/app/interlis', key: 'interlis' },
  { icon: IconTransform, to: '/app/konversion', key: 'convert' },
  { icon: IconMap2, to: '/app/daten', key: 'data' },
]

// Alone there is no seat to claim: the way starts with the data.
const LOCAL_STEPS: typeof STEPS = [
  { icon: IconCloudDownload, to: '/app/bundesdaten', key: 'federal' },
  ...STEPS.slice(1),
]

export function OverviewPage() {
  const { user } = useAuth()
  const { t, locale } = useI18n()
  const isLocal = user?.mode === 'local'
  const steps = isLocal ? LOCAL_STEPS : STEPS
  const { data: seats } = useQuery({
    queryKey: ['seats', 'mine'],
    queryFn: async () => (await api.get<SeatCredentials[]>('/seats/mine')).data,
  })
  const { data: jobs } = useQuery({
    queryKey: ['jobs'],
    queryFn: async () => (await api.get<Job[]>('/jobs')).data,
  })

  return (
    <Stack>
      <div>
        <Title order={2}>{t.overview.welcome(isLocal ? '' : (user?.display_name ?? ''))}</Title>
        <Text c="dimmed">
          {isLocal
            ? t.overview.localIntro
            : seats && seats.length > 0
              ? t.overview.yourAccess
              : t.overview.noSeat}
        </Text>
      </div>

      {seats && seats.length > 0 ? (
        <div>
          <Group justify="space-between" mb="xs">
            <Title order={4}>{t.overview.yourAccess}</Title>
            <Button size="xs" variant="subtle" component={Link} to="/app/zugang">
              {t.overview.showCredentials}
            </Button>
          </Group>
          <SeatCredentialsCard seat={seats[0]} compact />
        </div>
      ) : (
        <Alert color="blue" variant="light">
          <Link to="/app/zugang">{t.overview.claimSeat}</Link> — {t.overview.noSeat}
        </Alert>
      )}

      <SimpleGrid cols={{ base: 1, sm: 2 }}>
        {steps.map((step) => (
          <Card key={step.to} withBorder component={Link} to={step.to}>
            <Group gap="sm" mb="xs">
              <step.icon size={20} />
              <Text fw={600}>{t.overview.steps[step.key].title}</Text>
            </Group>
            <Text size="sm" c="dimmed">
              {t.overview.steps[step.key].text}
            </Text>
          </Card>
        ))}
      </SimpleGrid>

      <Card withBorder>
        <Group justify="space-between" mb="sm">
          <Title order={4}>{t.overview.recentJobs}</Title>
          <Button
            size="xs"
            variant="subtle"
            leftSection={<IconDownload size={14} />}
            component="a"
            href="/api/v1/me/export"
            download={t.overview.exportFileName}
          >
            {t.overview.exportData}
          </Button>
        </Group>
        <Stack gap="xs">
          {(jobs ?? []).slice(0, 8).map((job) => (
            <Group key={job.id} justify="space-between">
              <Text size="sm">{t.jobs.kind[job.kind] ?? job.kind}</Text>
              <Text size="sm" c={job.status === 'failed' ? 'red' : 'dimmed'}>
                {t.jobs.status[job.status] ?? job.status} · {new Date(job.created_at).toLocaleString(locale)}
              </Text>
            </Group>
          ))}
          {jobs && jobs.length === 0 && (
            <Text size="sm" c="dimmed">
              {t.overview.noJobs}
            </Text>
          )}
        </Stack>
      </Card>
    </Stack>
  )
}
