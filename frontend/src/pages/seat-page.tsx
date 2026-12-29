import {
  Alert,
  Anchor,
  Button,
  Card,
  Group,
  PasswordInput,
  Stack,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'

import { HintText } from '../components/hint-text'
import { SeatCredentialsCard } from '../components/seat-credentials'
import { api, errorMessage, formatDay, type DbAccess, type SeatCredentials } from '../lib/api'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'

/** Database access page: claim a seat, then show the QGIS/psql connection details. */
export function SeatPage() {
  const { t, locale } = useI18n()
  const { user } = useAuth()
  const isLocal = user?.mode === 'local'
  const isStaff = user?.role === 'admin' || user?.role === 'instructor'
  const queryClient = useQueryClient()
  const [courseCode, setCourseCode] = useState('')
  const [enrollmentKey, setEnrollmentKey] = useState('')
  const [error, setError] = useState<string | null>(null)

  const { data: seats } = useQuery({
    queryKey: ['seats', 'mine'],
    queryFn: async () => (await api.get<SeatCredentials[]>('/seats/mine')).data,
  })

  // The port is opened and closed with the course calendar. Saying so here saves
  // a participant from debugging a QGIS connection that cannot work today.
  const { data: access } = useQuery({
    queryKey: ['public', 'db-access'],
    queryFn: async () => (await api.get<DbAccess>('/public/db-access')).data,
    staleTime: 5 * 60_000,
  })

  const claim = useMutation({
    mutationFn: async () =>
      (
        await api.post<SeatCredentials>('/seats/claim', {
          course_code: courseCode,
          enrollment_key: enrollmentKey,
        })
      ).data,
    onSuccess: () => {
      setError(null)
      void queryClient.invalidateQueries({ queryKey: ['seats', 'mine'] })
    },
    onError: (err) => setError(errorMessage(err)),
  })

  let accessText: string | null = null
  if (access?.open && access.open_until) {
    accessText = t.seat.accessOpen(formatDay(access.open_until, locale))
  } else if (access && access.next_opening) {
    accessText = t.seat.accessOpensOn(formatDay(access.next_opening, locale))
  } else if (access) {
    accessText = t.seat.accessClosed
  }

  return (
    <Stack>
      <Title order={2}>{t.seat.title}</Title>

      {isLocal && <Text>{t.seat.localHint}</Text>}

      {accessText && !isLocal && (
        <Alert color={access?.open ? 'teal' : 'orange'} variant="light">
          <HintText>{accessText}</HintText>
        </Alert>
      )}

      {(seats ?? []).length === 0 && (
        <Card withBorder>
          <Stack>
            <Text>{t.seat.noSeat}</Text>
            {isStaff && (
              <Alert variant="light">
                {t.seat.staffHint}{' '}
                <Anchor component={Link} to="/app/kurse" size="sm">
                  {t.seat.staffLink}
                </Anchor>
              </Alert>
            )}
            <Group align="flex-end">
              <TextInput
                label={t.auth.courseCode}
                value={courseCode}
                onChange={(e) => setCourseCode(e.currentTarget.value.toLowerCase())}
              />
              <PasswordInput
                label={t.auth.enrollmentKey}
                value={enrollmentKey}
                onChange={(e) => setEnrollmentKey(e.currentTarget.value)}
              />
              <Button loading={claim.isPending} onClick={() => claim.mutate()}>
                {t.seat.claim}
              </Button>
            </Group>
            {error && <Alert color="red">{error}</Alert>}
          </Stack>
        </Card>
      )}

      {(seats ?? []).map((seat) => (
        <SeatCredentialsCard key={seat.db_role} seat={seat} />
      ))}
    </Stack>
  )
}
