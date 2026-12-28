import {
  Alert,
  Button,
  Card,
  Group,
  List,
  PasswordInput,
  Stack,
  Text,
  Title,
} from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'

import { api, errorMessage } from '../lib/api'
import { useAuth } from '../state/auth-context'
import { useConsent } from '../state/consent-context'
import { useI18n } from '../state/language-context'

const MIN_LENGTH = 12

export function AccountPage() {
  const { user, logout } = useAuth()
  const { t } = useI18n()
  const consent = useConsent()
  const navigate = useNavigate()

  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const [done, setDone] = useState(false)

  const mismatch = repeat.length > 0 && next !== repeat
  const tooShort = next.length > 0 && next.length < MIN_LENGTH

  const change = useMutation({
    mutationFn: async () =>
      api.post('/auth/password', { current_password: current, new_password: next }),
    onSuccess: () => {
      setDone(true)
      setCurrent('')
      setNext('')
      setRepeat('')
    },
  })

  const remove = useMutation({
    mutationFn: async () => api.delete('/me'),
    onSuccess: async () => {
      await logout()
      navigate('/login')
    },
  })

  return (
    <Stack maw={720}>
      <Title order={2}>{t.account.title}</Title>
      <Text c="dimmed" size="sm">
        {t.account.signedInAs(user?.email ?? '')}
      </Text>

      <Card withBorder>
        <Stack>
          <Title order={4}>{t.account.changePassword}</Title>
          <PasswordInput
            label={t.account.currentPassword}
            value={current}
            onChange={(e) => setCurrent(e.currentTarget.value)}
            autoComplete="current-password"
          />
          <PasswordInput
            label={t.account.newPassword}
            description={t.auth.minLength(MIN_LENGTH)}
            value={next}
            onChange={(e) => setNext(e.currentTarget.value)}
            error={tooShort ? t.auth.minLength(MIN_LENGTH) : null}
            autoComplete="new-password"
          />
          <PasswordInput
            label={t.account.repeatPassword}
            value={repeat}
            onChange={(e) => setRepeat(e.currentTarget.value)}
            error={mismatch ? t.account.mismatch : null}
            autoComplete="new-password"
          />

          {change.error && <Alert color="red">{errorMessage(change.error)}</Alert>}
          {done && <Alert color="teal">{t.account.changed}</Alert>}

          <Group>
            <Button
              loading={change.isPending}
              disabled={!current || next.length < MIN_LENGTH || next !== repeat}
              onClick={() => change.mutate()}
            >
              {t.account.changePassword}
            </Button>
          </Group>
        </Stack>
      </Card>

      <Card withBorder>
        <Stack>
          <Title order={4}>{t.account.myData}</Title>
          <Text size="sm">{t.account.myDataText}</Text>
          <Group>
            <Button
              variant="light"
              component="a"
              href="/api/v1/me/export"
              download={t.overview.exportFileName}
            >
              {t.account.export}
            </Button>
            <Button variant="subtle" onClick={consent.reopen}>
              {t.account.changeConsent}
            </Button>
          </Group>
        </Stack>
      </Card>

      <Card withBorder>
        <Stack>
          <Title order={4}>{t.account.deleteTitle}</Title>
          <Text size="sm">{t.account.deleteIntro}</Text>
          <List size="sm">
            {t.account.deleteItems.map((item, i) => (
              <List.Item key={i}>{item}</List.Item>
            ))}
          </List>
          {remove.error && <Alert color="red">{errorMessage(remove.error)}</Alert>}
          <Group>
            <Button
              color="red"
              variant="light"
              loading={remove.isPending}
              onClick={() => {
                if (window.confirm(t.account.deleteConfirm)) {
                  remove.mutate()
                }
              }}
            >
              {t.account.deleteButton}
            </Button>
          </Group>
        </Stack>
      </Card>
    </Stack>
  )
}
