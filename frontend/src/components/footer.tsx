import { Anchor, Divider, Group, Stack, Text } from '@mantine/core'
import { Link } from 'react-router'

import { CREDITS_PATH, creditsFor } from '../i18n/credits'
import { TERMS_PATH, termsFor } from '../i18n/terms'
import { useIsLocal } from '../state/auth-context'
import { useI18n } from '../state/language-context'

const YEAR = new Date().getFullYear()

/**
 * Page footer: authorship, licence, the legal links and — the part that matters
 * for a service handed to students — an explicit no-warranty notice. The full
 * terms live on the terms-of-use page; this states the essence on every page so
 * nobody has to go looking for it.
 */
export function AppFooter() {
  const { t, lang } = useI18n()
  const isLocal = useIsLocal()
  return (
    <Stack gap="xs" mt="xl" pb="md">
      <Divider />
      <Group justify="space-between" gap="sm" wrap="wrap">
        <Text size="xs" c="dimmed">
          {t.footer.copyright(YEAR)}{' '}
          <Anchor href="https://opensource.org/license/mit" target="_blank" rel="noopener noreferrer">
            {t.footer.licenseLink}
          </Anchor>
        </Text>
        <Group gap="sm">
          <Anchor component={Link} to={CREDITS_PATH} size="xs" c="dimmed">
            {creditsFor(lang).navLabel}
          </Anchor>
          {/* The legal texts speak to other people's users; alone, there are none. */}
          {!isLocal && (
            <>
              <Anchor component={Link} to={TERMS_PATH} size="xs" c="dimmed">
                {termsFor(lang).navLabel}
              </Anchor>
              <Anchor component={Link} to="/impressum" size="xs" c="dimmed">
                {t.nav.imprint}
              </Anchor>
              <Anchor component={Link} to="/datenschutz" size="xs" c="dimmed">
                {t.nav.privacy}
              </Anchor>
            </>
          )}
        </Group>
      </Group>
      <Text size="xs" c="dimmed">
        {t.footer.disclaimer}
      </Text>
    </Stack>
  )
}
