import { Stack, Text, Title } from '@mantine/core'

import { FederalDataCard } from '../components/federal-data'
import { federalFor } from '../i18n/federal'
import { useI18n } from '../state/language-context'

/** The two federal inventories of the exercises: load them, or renew them. */
export function FederalDataPage() {
  const { lang } = useI18n()
  const t = federalFor(lang)
  return (
    <Stack>
      <Title order={2}>{t.title}</Title>
      <Text c="dimmed" size="sm">
        {t.intro}
      </Text>
      <FederalDataCard />
      <Text size="sm">{t.next}</Text>
    </Stack>
  )
}
