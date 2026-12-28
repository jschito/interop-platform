import { Alert, Anchor, Button, Checkbox, Container, Group, List, Paper, Stack, Text, Title } from '@mantine/core'
import { useState } from 'react'

import { TERMS_PATH, termsFor } from '../i18n/terms'
import { TermsAcceptLabel } from '../pages/terms-page'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'
import { LanguageSwitch } from './preference-controls'

/**
 * Shown instead of the application while the signed-in account has not accepted
 * the terms of use in their current version: accounts older than the terms, and
 * everyone after TERMS_VERSION was bumped. New accounts never see it — they
 * accept when they register.
 *
 * The only ways out are to agree or to sign out. The essentials are repeated
 * here in three lines so that the clauses a participant would least expect
 * (no confidential data, no warranty, access ends) are not buried in the full
 * text; the full text is one click away and opens in a new tab.
 */
export function TermsGate() {
  const { acceptTerms, logout } = useAuth()
  const { lang } = useI18n()
  const tx = termsFor(lang)
  const [agreed, setAgreed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)

  const confirm = async () => {
    setBusy(true)
    setFailed(false)
    try {
      await acceptTerms()
    } catch {
      setFailed(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Container size={560} py={80}>
      <Group justify="center" mb="md">
        <LanguageSwitch />
      </Group>
      <Paper withBorder shadow="sm" p="lg" radius="md">
        <Stack>
          <Title order={3}>{tx.gate.title}</Title>
          <Text>{tx.gate.intro}</Text>
          <Text fw={600}>{tx.gate.summaryTitle}</Text>
          <List spacing="xs">
            {tx.gate.summary.map((line) => (
              <List.Item key={line}>{line}</List.Item>
            ))}
          </List>
          <Anchor href={TERMS_PATH} target="_blank" rel="noopener noreferrer">
            {tx.gate.readFull}
          </Anchor>
          <Checkbox
            checked={agreed}
            onChange={(e) => setAgreed(e.currentTarget.checked)}
            label={<TermsAcceptLabel />}
          />
          {failed && <Alert color="red">{tx.gate.failed}</Alert>}
          <Group justify="space-between">
            <Button variant="subtle" color="gray" onClick={() => void logout()}>
              {tx.gate.logout}
            </Button>
            <Button disabled={!agreed} loading={busy} onClick={() => void confirm()}>
              {tx.gate.confirm}
            </Button>
          </Group>
        </Stack>
      </Paper>
    </Container>
  )
}
