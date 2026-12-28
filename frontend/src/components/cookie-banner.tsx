import {
  Anchor,
  Button,
  Group,
  Modal,
  Paper,
  Stack,
  Switch,
  Text,
  Title,
} from '@mantine/core'
import { useState } from 'react'
import { Link } from 'react-router'

import { useConsent } from '../state/consent-context'
import { useI18n } from '../state/language-context'

/**
 * DSGVO/DSG cookie banner.
 *
 * Two things make it honest rather than decorative:
 *  - "Nur notwendige" is a button of the same weight as "Alle akzeptieren"; there
 *    is no dark pattern where declining takes more clicks than accepting.
 *  - Nothing beyond the session cookie is set before a decision, and no external
 *    request happens at all, so declining leaves the site fully functional.
 */
export function CookieBanner() {
  const consent = useConsent()
  const { t, lang } = useI18n()
  const [detailOpen, setDetailOpen] = useState(false)
  const [draft, setDraft] = useState<Record<string, boolean>>({})

  if (!consent.pending || consent.available.length === 0) return null

  const openDetails = () => {
    setDraft(Object.fromEntries(consent.available.map((c) => [c.key, c.required])))
    setDetailOpen(true)
  }

  return (
    <>
      <Paper
        withBorder
        shadow="md"
        p="md"
        style={{
          position: 'fixed',
          insetInline: 0,
          bottom: 0,
          zIndex: 400,
          borderRadius: 0,
        }}
      >
        <Stack gap="xs" maw={1100} mx="auto">
          <Title order={4}>{t.consent.title}</Title>
          <Text size="sm">
            {t.consent.text}{' '}
            <Anchor component={Link} to="/datenschutz">
              {t.consent.policyLink}
            </Anchor>
            .
          </Text>
          <Group justify="flex-end" gap="sm">
            <Button variant="subtle" onClick={openDetails}>
              {t.consent.settings}
            </Button>
            <Button variant="default" onClick={() => void consent.rejectOptional()}>
              {t.consent.necessaryOnly}
            </Button>
            <Button onClick={() => void consent.acceptAll()}>{t.consent.acceptAll}</Button>
          </Group>
        </Stack>
      </Paper>

      <Modal
        opened={detailOpen}
        onClose={() => setDetailOpen(false)}
        title={t.consent.dialogTitle}
        size="lg"
      >
        <Stack>
          {consent.available.map((category) => (
            <Paper key={category.key} withBorder p="sm">
              <Group justify="space-between" align="flex-start" wrap="nowrap">
                <div>
                  <Text fw={600}>{lang === 'en' ? category.label_en : category.label_de}</Text>
                  <Text size="sm" c="dimmed">
                    {lang === 'en' ? category.description_en : category.description_de}
                  </Text>
                </div>
                <Switch
                  checked={category.required || draft[category.key] === true}
                  disabled={category.required}
                  onChange={(event) =>
                    setDraft((d) => ({ ...d, [category.key]: event.currentTarget.checked }))
                  }
                />
              </Group>
            </Paper>
          ))}
          <Group justify="flex-end">
            <Button
              onClick={async () => {
                await consent.accept(draft)
                setDetailOpen(false)
              }}
            >
              {t.consent.save}
            </Button>
          </Group>
        </Stack>
      </Modal>
    </>
  )
}
