import { Alert, Anchor, Box, Container, Group, List, Loader, Stack, Text, Title } from '@mantine/core'
import { Link } from 'react-router'

import { OperatorNotice } from '../components/operator-notice'
import { fillTerms, TERMS_PATH, termsFor } from '../i18n/terms'
import type { TermsClause } from '../i18n/terms.de'
import { siteHost, useOperator } from '../lib/operator'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'

/**
 * The terms of use, in German (authoritative) and English (courtesy translation).
 *
 * Public like the privacy policy and the imprint: whoever registers has to be able
 * to read them before an account exists. The text lives in i18n/terms.*.ts as
 * numbered clauses; this page only lays them out, so the two languages cannot
 * drift apart in structure.
 *
 * The terms are the operator's. Who that is comes from the server's settings; on
 * an instance without an operator there are none, and the page says so.
 */
export function TermsPage() {
  const { lang } = useI18n()
  const { user } = useAuth()
  const { operator, loading } = useOperator()
  if (loading) return <Loader m="xl" />
  if (!operator) return <OperatorNotice title={termsFor(lang).title} />
  const tx = fillTerms(termsFor(lang), operator, siteHost(), lang)

  return (
    <Container size="md" py="xl">
      <Stack>
        <Title order={2}>{tx.title}</Title>
        <Text size="sm" c="dimmed">
          {tx.subtitle}
        </Text>
        {tx.translationNote && (
          <Alert color="gray" variant="light">
            {tx.translationNote}
          </Alert>
        )}

        {tx.sections.map((section) => (
          <Stack key={section.no} gap="xs">
            <Title order={4}>
              {section.no}. {section.title}
            </Title>
            {section.clauses.map((clause) => (
              <Clause key={clause.no} clause={clause} />
            ))}
          </Stack>
        ))}

        <Text size="sm" c="dimmed">
          {tx.updated}
        </Text>

        <Group gap="md">
          <Anchor component={Link} to="/datenschutz">
            {tx.privacyLink}
          </Anchor>
          <Anchor component={Link} to="/impressum">
            {tx.imprintLink}
          </Anchor>
          <Anchor component={Link} to={user ? '/app' : '/login'}>
            {user ? tx.backToApp : tx.backToLogin}
          </Anchor>
        </Group>
      </Stack>
    </Container>
  )
}

/** One numbered clause: the number in its own column, the text hanging beside it. */
function Clause({ clause }: { clause: TermsClause }) {
  return (
    <Group align="flex-start" wrap="nowrap" gap="sm">
      <Text fw={600} c="dimmed" w={44} style={{ flexShrink: 0 }}>
        {clause.no}
      </Text>
      <Box style={{ flex: 1, minWidth: 0 }}>
        <Text>{clause.text}</Text>
        {clause.items && (
          <List type="ordered" listStyleType="lower-alpha" mt={4} spacing={2}>
            {clause.items.map((item) => (
              <List.Item key={item}>{item}</List.Item>
            ))}
          </List>
        )}
      </Box>
    </Group>
  )
}

/**
 * "I have read the terms of use and agree to them", with the middle part a link.
 * The link opens a new tab so a half-filled registration form is not lost.
 */
export function TermsAcceptLabel() {
  const { lang } = useI18n()
  const tx = termsFor(lang)
  return (
    <>
      {tx.accept.before}
      <Anchor href={TERMS_PATH} target="_blank" rel="noopener noreferrer" inherit>
        {tx.accept.link}
      </Anchor>
      {tx.accept.after}
    </>
  )
}
