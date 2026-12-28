import { Alert, Anchor, Box, Container, Divider, Group, List, Stack, Text, Title } from '@mantine/core'
import { Link } from 'react-router'

import { creditsFor, ISSUES_URL, LITERATURE, SOURCE_URL } from '../i18n/credits'
import type { CreditEntry } from '../i18n/credits.de'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'

/**
 * Acknowledgements: whose standards, research, tools, data and teaching
 * material the platform is built on.
 *
 * Public like the legal pages — the people named here should be able to read
 * it without an account. The text lives in i18n/credits.*.ts as sections of
 * entries; this page only lays them out, so the two languages keep one shape.
 */
export function CreditsPage() {
  const { lang } = useI18n()
  const { user } = useAuth()
  const tx = creditsFor(lang)
  const [beforeIssues, afterIssues] = tx.missingText.split('{issues}')

  return (
    <Container size="md" py="xl">
      <Stack gap="lg">
        <Stack gap="xs">
          <Title order={2}>{tx.title}</Title>
          <Text>{tx.lead}</Text>
        </Stack>

        {tx.sections.map((section) => (
          <Stack key={section.id} gap="sm" id={section.id}>
            <Divider />
            <Title order={3} size="h4">
              {section.title}
            </Title>
            {section.intro && (
              <Text size="sm" c="dimmed">
                {section.intro}
              </Text>
            )}
            {section.entries.map((entry) => (
              <Entry key={entry.name} entry={entry} />
            ))}
            {section.note && (
              <Alert color="gray" variant="light">
                {section.note}
              </Alert>
            )}
          </Stack>
        ))}

        <Stack gap="sm" id="literature">
          <Divider />
          <Title order={3} size="h4">
            {tx.literatureTitle}
          </Title>
          <Text size="sm" c="dimmed">
            {tx.literatureIntro}
          </Text>
          <List spacing="xs" size="sm">
            {LITERATURE.map((item) => (
              <List.Item key={item.text}>
                {item.text}
                {item.url && (
                  <>
                    {' '}
                    <ExternalLink href={item.url}>PDF</ExternalLink>
                  </>
                )}
              </List.Item>
            ))}
          </List>
        </Stack>

        <Stack gap="xs" id="source">
          <Divider />
          <Title order={3} size="h4">
            {tx.sourceTitle}
          </Title>
          <Text>{tx.sourceText}</Text>
          <Text>
            <ExternalLink href={SOURCE_URL}>{tx.sourceLink}</ExternalLink>
          </Text>
        </Stack>

        <Stack gap="xs">
          <Divider />
          <Title order={3} size="h4">
            {tx.missingTitle}
          </Title>
          <Text>
            {beforeIssues}
            <ExternalLink href={ISSUES_URL}>{tx.issuesLink}</ExternalLink>
            {afterIssues}
          </Text>
        </Stack>

        <Group gap="md">
          <Anchor component={Link} to={user ? '/app' : '/login'}>
            {user ? tx.backToApp : tx.backToLogin}
          </Anchor>
        </Group>
      </Stack>
    </Container>
  )
}

/** One acknowledgement: who, in which role, for what — and where to find them. */
function Entry({ entry }: { entry: CreditEntry }) {
  return (
    <Box>
      <Text fw={600}>{entry.name}</Text>
      {entry.detail && (
        <Text size="sm" c="dimmed">
          {entry.detail}
        </Text>
      )}
      <Text mt={2}>{entry.text}</Text>
      {entry.url && (
        <Text size="sm" mt={2}>
          <ExternalLink href={entry.url}>{hostOf(entry.url)}</ExternalLink>
        </Text>
      )}
    </Box>
  )
}

function ExternalLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Anchor href={href} target="_blank" rel="noopener noreferrer" inherit>
      {children}
    </Anchor>
  )
}

/** The link text of a source: its host and path, without scheme and "www.". */
function hostOf(url: string): string {
  return url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '')
}
