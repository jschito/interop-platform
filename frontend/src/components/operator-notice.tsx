import { Alert, Anchor, Code, Container, Group, Stack, Text, Title } from '@mantine/core'
import { Link } from 'react-router'

import { CREDITS_PATH, creditsFor, SOURCE_URL } from '../i18n/credits'
import { useAuth } from '../state/auth-context'
import { useI18n } from '../state/language-context'

const TEXT = {
  de: {
    alert: 'Der Betreiber dieser Instanz hat keine Angaben hinterlegt.',
    body: [
      'Ein Impressum, eine Datenschutzerklärung und Nutzungsbedingungen stammen von dem, der eine ' +
        'Instanz dieser Lernplattform betreibt. Für diese Instanz liegen keine vor. Verantwortlich ' +
        'für sie – auch für die Bearbeitung von Personendaten – ist, wer sie betreibt.',
      'Die Software selbst ist freie Software unter der MIT-Lizenz und wird ohne jede Gewähr zur ' +
        'Verfügung gestellt. Ihre Autoren sind für diese Instanz nicht verantwortlich.',
    ],
    operatorTitle: 'Sie betreiben diese Instanz?',
    operatorBefore: 'Tragen Sie in den Einstellungen des Servers ein, wer Sie sind: ',
    operatorAfter:
      ' (siehe deploy/.env.example). Die Seiten zeigen dann die mitgelieferten Texte mit Ihren ' +
      'Angaben. Prüfen Sie, ob diese Texte auf Ihren Betrieb zutreffen, und passen Sie sie an.',
    source: 'Quellcode',
    backToApp: 'Zurück zur Anwendung',
    backToLogin: 'Zur Anmeldung',
  },
  en: {
    alert: 'The operator of this instance has not provided any details.',
    body: [
      'An imprint, a privacy policy and terms of use come from whoever runs an instance of this ' +
        'learning platform. There are none for this instance. Responsible for it — including for ' +
        'the processing of personal data — is whoever runs it.',
      'The software itself is free software under the MIT licence and is provided without any ' +
        'warranty. Its authors are not responsible for this instance.',
    ],
    operatorTitle: 'Do you run this instance?',
    operatorBefore: 'Say who you are in the settings of the server: ',
    operatorAfter:
      ' (see deploy/.env.example). The pages then show the texts shipped with the software, with ' +
      'your details. Check that these texts are true for your operation, and adapt them.',
    source: 'Source code',
    backToApp: 'Back to the application',
    backToLogin: 'To the sign-in page',
  },
} as const

/**
 * What the imprint, the privacy policy and the terms of use show on an instance
 * whose operator is not configured: that there is nobody these texts could
 * speak for — instead of a text in somebody else's name.
 */
export function OperatorNotice({ title }: { title: string }) {
  const { lang } = useI18n()
  const { user } = useAuth()
  const tx = TEXT[lang === 'en' ? 'en' : 'de']

  return (
    <Container size="md" py="xl">
      <Stack>
        <Title order={2}>{title}</Title>
        <Alert color="yellow" variant="light" title={tx.alert}>
          <Stack gap="xs">
            {tx.body.map((paragraph) => (
              <Text key={paragraph} size="sm">
                {paragraph}
              </Text>
            ))}
          </Stack>
        </Alert>

        <Title order={4}>{tx.operatorTitle}</Title>
        <Text>
          {tx.operatorBefore}
          <Code>OPERATOR_NAME</Code>, <Code>OPERATOR_PLACE</Code>, <Code>OPERATOR_EMAIL</Code>
          {tx.operatorAfter}
        </Text>

        <Group gap="md">
          <Anchor href={SOURCE_URL} target="_blank" rel="noopener noreferrer">
            {tx.source}
          </Anchor>
          <Anchor component={Link} to={CREDITS_PATH}>
            {creditsFor(lang).navLabel}
          </Anchor>
          <Anchor component={Link} to={user ? '/app' : '/login'}>
            {user ? tx.backToApp : tx.backToLogin}
          </Anchor>
        </Group>
      </Stack>
    </Container>
  )
}
