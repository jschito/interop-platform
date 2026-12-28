import { Alert, Badge, Box, Button, Code, Group, Loader, Stack, Text } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'

import { api, type Job } from '../lib/api'
import { LOCAL_COMMAND_KINDS } from '../lib/local-command'
import { useI18n } from '../state/language-context'
import { JobLocalCommand } from './local-command'

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])

const COLOR: Record<string, string> = {
  queued: 'gray',
  running: 'blue',
  succeeded: 'teal',
  failed: 'red',
  cancelled: 'orange',
}

/**
 * Live view of one job. Polls while the job is unfinished and stops as soon as it
 * reaches a terminal state, so an idle tab makes no requests.
 */
export function JobPanel({ jobId }: { jobId: string }) {
  const { t } = useI18n()
  const { data: job, isLoading } = useQuery({
    queryKey: ['job', jobId],
    queryFn: async () => (await api.get<Job>(`/jobs/${jobId}`)).data,
    refetchInterval: (query) => (TERMINAL.has(query.state.data?.status ?? '') ? false : 1500),
  })

  if (isLoading || !job) return <Loader size="sm" />

  return (
    <Stack gap="xs">
      <Group>
        <Badge color={COLOR[job.status] ?? 'gray'}>{t.jobs.status[job.status] ?? job.status}</Badge>
        <Text size="sm" c="dimmed">
          {t.jobs.kind[job.kind] ?? job.kind}
        </Text>
        {job.status === 'running' && <Loader size="xs" />}
        {job.status === 'succeeded' && job.output_path && (
          <Button
            size="xs"
            component="a"
            href={`/api/v1/jobs/${job.id}/output`}
            // Same-origin download; the browser gets the filename from the API.
            download
          >
            {t.jobs.download}
          </Button>
        )}
      </Group>

      {job.error && (
        <Alert color="red" title={t.jobs.failed}>
          {job.error}
        </Alert>
      )}

      <Box
        style={{
          maxHeight: 340,
          overflow: 'auto',
          background: 'var(--mantine-color-dark-8)',
          borderRadius: 6,
        }}
        p="sm"
      >
        <Code block style={{ background: 'transparent', color: 'var(--mantine-color-gray-3)' }}>
          {job.log || '…'}
        </Code>
      </Box>

      {/* The service is a front end over a command-line tool: show the command. */}
      {LOCAL_COMMAND_KINDS.has(job.kind) && <JobLocalCommand jobId={job.id} />}
    </Stack>
  )
}
