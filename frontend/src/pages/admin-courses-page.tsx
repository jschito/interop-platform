import {
  Alert,
  Badge,
  Button,
  Card,
  Checkbox,
  Code,
  Group,
  Modal,
  NumberInput,
  PasswordInput,
  Stack,
  Switch,
  Table,
  TagsInput,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { FederalDataCard } from '../components/federal-data'
import { addDays, api, errorMessage, type Course, type Seat } from '../lib/api'
import { useI18n } from '../state/language-context'

/** Course administration — the web replacement for generate_users.bat & friends. */
export function AdminCoursesPage() {
  const { t } = useI18n()
  const queryClient = useQueryClient()
  const [createOpen, setCreateOpen] = useState(false)
  const [editing, setEditing] = useState<Course | null>(null)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { data: courses } = useQuery({
    queryKey: ['admin', 'courses'],
    queryFn: async () => (await api.get<Course[]>('/admin/courses')).data,
  })

  const remove = useMutation({
    mutationFn: async (code: string) => api.delete(`/admin/courses/${code}`),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['admin', 'courses'] }),
    onError: (err) => setError(errorMessage(err)),
  })

  return (
    <Stack>
      <Group justify="space-between">
        <Title order={2}>{t.admin.title}</Title>
        <Button onClick={() => setCreateOpen(true)}>{t.admin.newCourse}</Button>
      </Group>

      {error && <Alert color="red">{error}</Alert>}

      {(courses ?? []).map((course) => (
        <Card key={course.id} withBorder>
          <Group justify="space-between" align="flex-start">
            <div>
              <Group gap="xs">
                <Title order={4}>{course.title}</Title>
                <Badge variant="light">{course.code}</Badge>
                {!course.is_open && <Badge color="gray">{t.admin.closed}</Badge>}
              </Group>
              <Text size="sm" c="dimmed">
                {course.starts_on} – {course.ends_on} ·{' '}
                {t.admin.summary(
                  course.seats_claimed,
                  course.seat_count,
                  course.schema_suffixes.join(', '),
                )}
              </Text>
              <Text size="sm" c="dimmed">
                {t.admin.accessWindow(course.starts_on, addDays(course.ends_on, course.grace_days))}
              </Text>
            </div>
            <Group gap="xs">
              <Button size="xs" variant="light" onClick={() => setEditing(course)}>
                {t.admin.edit}
              </Button>
              <Button
                size="xs"
                variant="light"
                component="a"
                href={`/api/v1/admin/courses/${course.code}/credentials.csv`}
              >
                {t.admin.credentialsCsv}
              </Button>
              <Button
                size="xs"
                variant="subtle"
                onClick={() => setExpanded(expanded === course.code ? null : course.code)}
              >
                {t.admin.seats}
              </Button>
              <Button
                size="xs"
                color="red"
                variant="subtle"
                onClick={() => {
                  if (window.confirm(t.admin.confirmDelete(course.code))) {
                    remove.mutate(course.code)
                  }
                }}
              >
                {t.admin.delete}
              </Button>
            </Group>
          </Group>

          {expanded === course.code && <SeatTable code={course.code} />}
        </Card>
      ))}

      <FederalDataCard />

      <CreateCourseModal opened={createOpen} onClose={() => setCreateOpen(false)} />
      {editing && (
        // Keyed by course, so the form starts from that course's values.
        <EditCourseModal key={editing.code} course={editing} onClose={() => setEditing(null)} />
      )}
    </Stack>
  )
}

function SeatTable({ code }: { code: string }) {
  const { t } = useI18n()
  const queryClient = useQueryClient()
  const { data: seats } = useQuery({
    queryKey: ['admin', 'seats', code],
    queryFn: async () => (await api.get<Seat[]>(`/admin/courses/${code}/seats`)).data,
  })

  const reset = useMutation({
    mutationFn: async (seatNo: number) =>
      api.post(`/admin/courses/${code}/seats/${seatNo}/reset`),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['admin', 'seats', code] }),
  })

  return (
    <Table mt="md" withTableBorder fz="sm">
      <Table.Thead>
        <Table.Tr>
          <Table.Th>{t.admin.colNo}</Table.Th>
          <Table.Th>{t.admin.colRole}</Table.Th>
          <Table.Th>{t.admin.colClaimedBy}</Table.Th>
          <Table.Th />
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {(seats ?? []).map((seat) => (
          <Table.Tr key={seat.id}>
            <Table.Td>{seat.seat_no}</Table.Td>
            <Table.Td>
              <Code>{seat.db_role}</Code>
            </Table.Td>
            <Table.Td>{seat.claimed_by_email ?? <Text c="dimmed">{t.admin.free}</Text>}</Table.Td>
            <Table.Td>
              <Button
                size="compact-xs"
                variant="subtle"
                loading={reset.isPending}
                onClick={() => reset.mutate(seat.seat_no)}
              >
                {t.admin.resetPassword}
              </Button>
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  )
}

/**
 * Dates, grace period, title, registration and enrollment key of an existing
 * course. Only what changed is sent; moving the end or the grace period moves
 * every seat's credential expiry and the database port window with it.
 */
function EditCourseModal({ course, onClose }: { course: Course; onClose: () => void }) {
  const { t } = useI18n()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const [form, setForm] = useState({
    title: course.title,
    starts_on: course.starts_on,
    ends_on: course.ends_on,
    grace_days: course.grace_days,
    is_open: course.is_open,
    enrollment_key: '',
    remove_key: false,
  })

  const save = useMutation({
    mutationFn: async () => {
      const body: Record<string, unknown> = {}
      if (form.title !== course.title) body.title = form.title
      if (form.starts_on !== course.starts_on) body.starts_on = form.starts_on
      if (form.ends_on !== course.ends_on) body.ends_on = form.ends_on
      if (form.grace_days !== course.grace_days) body.grace_days = form.grace_days
      if (form.is_open !== course.is_open) body.is_open = form.is_open
      if (form.remove_key) body.enrollment_key = ''
      else if (form.enrollment_key) body.enrollment_key = form.enrollment_key
      return api.patch(`/admin/courses/${course.code}`, body)
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['admin', 'courses'] })
      onClose()
    },
    onError: (err) => setError(errorMessage(err)),
  })

  const lastDay = form.ends_on ? addDays(form.ends_on, form.grace_days) : ''

  return (
    <Modal opened onClose={onClose} title={t.admin.editTitle(course.code)} size="lg">
      <Stack>
        <Text size="sm" c="dimmed">
          {t.admin.editIntro}
        </Text>
        <TextInput
          label={t.admin.courseTitle}
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.currentTarget.value })}
        />
        <Group grow align="flex-start">
          <TextInput
            label={t.admin.startsOn}
            type="date"
            value={form.starts_on}
            onChange={(e) => setForm({ ...form, starts_on: e.currentTarget.value })}
          />
          <TextInput
            label={t.admin.endsOn}
            type="date"
            value={form.ends_on}
            onChange={(e) => setForm({ ...form, ends_on: e.currentTarget.value })}
          />
          <NumberInput
            label={t.admin.graceDays}
            description={t.admin.graceDaysDescription}
            min={0}
            max={365}
            value={form.grace_days}
            onChange={(v) => setForm({ ...form, grace_days: Number(v) || 0 })}
          />
        </Group>
        {form.starts_on && lastDay && (
          <Alert variant="light" color="blue">
            {t.admin.accessWindow(form.starts_on, lastDay)}
          </Alert>
        )}
        <Switch
          label={t.admin.isOpen}
          description={t.admin.isOpenDescription}
          checked={form.is_open}
          onChange={(e) => setForm({ ...form, is_open: e.currentTarget.checked })}
        />
        <PasswordInput
          label={t.admin.newEnrollmentKey}
          description={t.admin.newEnrollmentKeyDescription}
          value={form.enrollment_key}
          disabled={form.remove_key}
          onChange={(e) => setForm({ ...form, enrollment_key: e.currentTarget.value })}
        />
        {course.has_enrollment_key && (
          <Checkbox
            label={t.admin.removeEnrollmentKey}
            checked={form.remove_key}
            onChange={(e) => setForm({ ...form, remove_key: e.currentTarget.checked })}
          />
        )}
        {error && <Alert color="red">{error}</Alert>}
        <Group justify="flex-end">
          <Button variant="default" onClick={onClose}>
            {t.common.cancel}
          </Button>
          <Button loading={save.isPending} onClick={() => save.mutate()}>
            {t.admin.save}
          </Button>
        </Group>
      </Stack>
    </Modal>
  )
}

function CreateCourseModal({ opened, onClose }: { opened: boolean; onClose: () => void }) {
  const { t } = useI18n()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const [form, setForm] = useState({
    code: '',
    title: '',
    seat_count: 30,
    seat_pad: 2,
    schema_suffixes: ['kgs', 'isos', 'result'],
    starts_on: '',
    ends_on: '',
    grace_days: 70,
    enrollment_key: '',
  })

  const create = useMutation({
    mutationFn: async () =>
      api.post('/admin/courses', {
        ...form,
        enrollment_key: form.enrollment_key || null,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['admin', 'courses'] })
      onClose()
    },
    onError: (err) => setError(errorMessage(err)),
  })

  return (
    <Modal opened={opened} onClose={onClose} title={t.admin.createTitle} size="lg">
      <Stack>
        <Text size="sm" c="dimmed">
          {t.admin.createIntro}
        </Text>
        <Group grow>
          <TextInput
            label={t.admin.code}
            description={t.admin.codeDescription}
            value={form.code}
            onChange={(e) =>
              setForm({ ...form, code: e.currentTarget.value.toLowerCase().replace(/\s/g, '') })
            }
          />
          <TextInput
            label={t.admin.courseTitle}
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.currentTarget.value })}
          />
        </Group>
        <Group grow>
          <NumberInput
            label={t.admin.seatCount}
            min={1}
            max={200}
            value={form.seat_count}
            onChange={(v) => setForm({ ...form, seat_count: Number(v) || 1 })}
          />
          <NumberInput
            label={t.admin.seatPad}
            description={t.admin.seatPadDescription}
            min={1}
            max={4}
            value={form.seat_pad}
            onChange={(v) => setForm({ ...form, seat_pad: Number(v) || 2 })}
          />
        </Group>
        <TagsInput
          label={t.admin.suffixes}
          description={t.admin.suffixesDescription}
          value={form.schema_suffixes}
          onChange={(v) => setForm({ ...form, schema_suffixes: v })}
        />
        <Group grow>
          <TextInput
            label={t.admin.startsOn}
            type="date"
            value={form.starts_on}
            onChange={(e) => setForm({ ...form, starts_on: e.currentTarget.value })}
          />
          <TextInput
            label={t.admin.endsOn}
            type="date"
            value={form.ends_on}
            onChange={(e) => setForm({ ...form, ends_on: e.currentTarget.value })}
          />
          <NumberInput
            label={t.admin.graceDays}
            description={t.admin.graceDaysDescription}
            min={0}
            max={365}
            value={form.grace_days}
            onChange={(v) => setForm({ ...form, grace_days: Number(v) || 0 })}
          />
        </Group>
        <PasswordInput
          label={t.admin.enrollmentKey}
          description={t.admin.enrollmentKeyDescription}
          value={form.enrollment_key}
          onChange={(e) => setForm({ ...form, enrollment_key: e.currentTarget.value })}
        />
        {error && <Alert color="red">{error}</Alert>}
        <Group justify="flex-end">
          <Button variant="default" onClick={onClose}>
            {t.common.cancel}
          </Button>
          <Button loading={create.isPending} onClick={() => create.mutate()}>
            {t.admin.create}
          </Button>
        </Group>
      </Stack>
    </Modal>
  )
}
