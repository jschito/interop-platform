import {
  Alert,
  Anchor,
  Button,
  Checkbox,
  Container,
  Group,
  Paper,
  PasswordInput,
  Stack,
  Tabs,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router'

import { CookieBanner } from '../components/cookie-banner'
import { LanguageSwitch } from '../components/preference-controls'
import { CREDITS_PATH, creditsFor } from '../i18n/credits'
import { TERMS_PATH, termsFor } from '../i18n/terms'
import { useOperator } from '../lib/operator'
import { errorMessage } from '../lib/api'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'
import { TermsAcceptLabel } from './terms-page'

export function LoginPage() {
  const { login, register } = useAuth()
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [courseCode, setCourseCode] = useState('')
  const [enrollmentKey, setEnrollmentKey] = useState('')
  // Not pre-ticked: agreeing to the terms of use has to be the participant's own act.
  const [acceptTerms, setAcceptTerms] = useState(false)
  // Terms are the operator's; an instance without one has none to agree to.
  const { termsRequired } = useOperator()

  const submit = async (mode: 'login' | 'register') => {
    setBusy(true)
    setError(null)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register({
          email,
          password,
          display_name: displayName,
          course_code: courseCode,
          enrollment_key: enrollmentKey,
          accept_terms: acceptTerms,
        })
      }
      navigate('/app')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Container size={460} py={80}>
      <Group justify="center" mb="md">
        <LanguageSwitch />
      </Group>
      <Group justify="center" mb="sm">
        <img src="/favicon.svg" alt="" width={64} height={64} />
      </Group>
      <Title order={2} ta="center">
        {t.common.appName}
      </Title>
      <Text c="dimmed" size="sm" ta="center" mt="xs">
        {t.auth.tagline}
      </Text>

      <Paper withBorder shadow="sm" p="lg" mt="xl" radius="md">
        <Tabs defaultValue="login" onChange={() => setError(null)}>
          <Tabs.List grow>
            <Tabs.Tab value="login">{t.auth.login}</Tabs.Tab>
            <Tabs.Tab value="register">{t.auth.register}</Tabs.Tab>
          </Tabs.List>

          <Tabs.Panel value="login" pt="md">
            <Stack>
              <TextInput
                label={t.auth.email}
                type="email"
                value={email}
                onChange={(e) => setEmail(e.currentTarget.value)}
                required
              />
              <PasswordInput
                label={t.auth.password}
                value={password}
                onChange={(e) => setPassword(e.currentTarget.value)}
                required
              />
              <Button loading={busy} onClick={() => void submit('login')}>
                {t.auth.login}
              </Button>
              <Text size="xs" c="dimmed" ta="center">
                {t.auth.forgotPassword}
              </Text>
            </Stack>
          </Tabs.Panel>

          <Tabs.Panel value="register" pt="md">
            <Stack>
              <Text size="sm" c="dimmed">
                {t.auth.registerHint}
              </Text>
              <TextInput
                label={t.auth.name}
                value={displayName}
                onChange={(e) => setDisplayName(e.currentTarget.value)}
              />
              <TextInput
                label={t.auth.email}
                type="email"
                value={email}
                onChange={(e) => setEmail(e.currentTarget.value)}
                required
              />
              <PasswordInput
                label={t.auth.password}
                description={t.auth.minLength(12)}
                value={password}
                onChange={(e) => setPassword(e.currentTarget.value)}
                required
              />
              <TextInput
                label={t.auth.courseCode}
                placeholder={t.auth.courseCodeExample}
                value={courseCode}
                onChange={(e) => setCourseCode(e.currentTarget.value.toLowerCase())}
                required
              />
              <PasswordInput
                label={t.auth.enrollmentKey}
                value={enrollmentKey}
                onChange={(e) => setEnrollmentKey(e.currentTarget.value)}
                required
              />
              {termsRequired && (
                <Checkbox
                  checked={acceptTerms}
                  onChange={(e) => setAcceptTerms(e.currentTarget.checked)}
                  label={<TermsAcceptLabel />}
                />
              )}
              <Button
                loading={busy}
                disabled={termsRequired && !acceptTerms}
                onClick={() => void submit('register')}
              >
                {t.auth.createAccount}
              </Button>
            </Stack>
          </Tabs.Panel>
        </Tabs>

        {error && (
          <Alert color="red" mt="md">
            {error}
          </Alert>
        )}
      </Paper>

      <Text ta="center" size="xs" c="dimmed" mt="md">
        <Anchor component={Link} to={TERMS_PATH} size="xs">
          {termsFor(lang).navLabel}
        </Anchor>
        {' · '}
        <Anchor component={Link} to="/datenschutz" size="xs">
          {t.nav.privacy}
        </Anchor>
        {' · '}
        <Anchor component={Link} to="/impressum" size="xs">
          {t.nav.imprint}
        </Anchor>
        {' · '}
        <Anchor component={Link} to={CREDITS_PATH} size="xs">
          {creditsFor(lang).navLabel}
        </Anchor>
      </Text>
      <CookieBanner />
    </Container>
  )
}
