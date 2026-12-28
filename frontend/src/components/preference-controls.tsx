import {
  ActionIcon,
  SegmentedControl,
  Tooltip,
  useComputedColorScheme,
  useMantineColorScheme,
} from '@mantine/core'
import { IconMoon, IconSun } from '@tabler/icons-react'

import type { Lang } from '../i18n'
import { useI18n } from '../state/language-context'

/** DE | EN. Remembered across visits only with the 'preferences' consent. */
export function LanguageSwitch() {
  const { lang, setLang, t } = useI18n()
  return (
    <SegmentedControl
      size="xs"
      value={lang}
      onChange={(value) => setLang(value as Lang)}
      aria-label={t.common.language}
      data={[
        { value: 'de', label: 'DE' },
        { value: 'en', label: 'EN' },
      ]}
    />
  )
}

/**
 * Light/dark override. Until it is used the site follows the operating system,
 * so most visitors never need it — and never have anything stored.
 */
export function ColorSchemeToggle() {
  const { t } = useI18n()
  const { setColorScheme } = useMantineColorScheme()
  const computed = useComputedColorScheme('light')
  return (
    <Tooltip label={t.common.colorScheme}>
      <ActionIcon
        variant="subtle"
        color="gray"
        aria-label={t.common.colorScheme}
        onClick={() => setColorScheme(computed === 'dark' ? 'light' : 'dark')}
      >
        {computed === 'dark' ? <IconSun size={18} /> : <IconMoon size={18} />}
      </ActionIcon>
    </Tooltip>
  )
}
