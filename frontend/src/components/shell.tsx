import { AppShell, Anchor, Badge, Burger, Button, Group, NavLink, Text } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import {
  IconChecklist,
  IconPlugConnected,
  IconCloudDownload,
  IconDatabase,
  IconFileImport,
  IconLayoutDashboard,
  IconMap2,
  IconSchool,
  IconShare,
  IconArrowsShuffle,
  IconSitemap,
  IconTable,
  IconTransform,
  IconUser,
  IconWorld,
} from '@tabler/icons-react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router'

import type { Messages } from '../i18n'
import { federalFor } from '../i18n/federal'
import { CREDITS_PATH, creditsFor } from '../i18n/credits'
import { TERMS_PATH, termsFor } from '../i18n/terms'
import { useAuth, useIsLocal } from '../state/auth-context'
import { useConsent } from '../state/consent-context'
import { useI18n } from '../state/language-context'
import { CookieBanner } from './cookie-banner'
import { AppFooter } from './footer'
import { ColorSchemeToggle, LanguageSwitch } from './preference-controls'

const NAV: { to: string; key: keyof Messages['nav']; icon: typeof IconDatabase }[] = [
  { to: '/app', key: 'overview', icon: IconLayoutDashboard },
  { to: '/app/zugang', key: 'seat', icon: IconDatabase },
  { to: '/app/konversion', key: 'convert', icon: IconTransform },
  { to: '/app/interlis', key: 'interlis', icon: IconFileImport },
  { to: '/app/validierung', key: 'validate', icon: IconChecklist },
  { to: '/app/modell-diagramm', key: 'diagram', icon: IconSitemap },
  { to: '/app/transformation', key: 'transform', icon: IconArrowsShuffle },
  { to: '/app/mddtwr', key: 'mddtwr', icon: IconArrowsShuffle },
  { to: '/app/daten', key: 'data', icon: IconMap2 },
  { to: '/app/csv', key: 'csv', icon: IconTable },
  { to: '/app/linked-data', key: 'linkedData', icon: IconShare },
  { to: '/app/ogc', key: 'ogc', icon: IconWorld },
  { to: '/app/mcp', key: 'mcp', icon: IconPlugConnected },
]

export function Shell() {
  const [opened, { toggle }] = useDisclosure()
  const { user, logout } = useAuth()
  const { t, lang } = useI18n()
  const consent = useConsent()
  const location = useLocation()
  const navigate = useNavigate()

  const isLocal = useIsLocal()
  const isStaff = user?.role === 'admin' || user?.role === 'instructor'

  return (
    <AppShell
      header={{ height: 56 }}
      navbar={{ width: 260, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding="md"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Group gap="sm">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <img src="/favicon.svg" alt="" width={26} height={26} />
            <Text fw={700}>{t.common.appName}</Text>
            <Badge variant="light" visibleFrom="sm" tt="none">
              {window.location.host}
            </Badge>
          </Group>
          <Group gap="sm">
            <LanguageSwitch />
            <ColorSchemeToggle />
            {!isLocal && (
              <>
                <Anchor component={Link} to="/app/konto" size="sm" c="dimmed" visibleFrom="sm">
                  {user?.email}
                </Anchor>
                <Button
                  size="xs"
                  variant="subtle"
                  onClick={async () => {
                    await logout()
                    navigate('/login')
                  }}
                >
                  {t.nav.logout}
                </Button>
              </>
            )}
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            component={Link}
            to={item.to}
            label={t.nav[item.key]}
            leftSection={<item.icon size={18} />}
            active={location.pathname === item.to}
          />
        ))}
        {isStaff && (
          <NavLink
            component={Link}
            to="/app/bundesdaten"
            label={federalFor(lang).title}
            leftSection={<IconCloudDownload size={18} />}
            active={location.pathname === '/app/bundesdaten'}
          />
        )}
        {isStaff && !isLocal && (
          <NavLink
            component={Link}
            to="/app/kurse"
            label={t.nav.courses}
            leftSection={<IconSchool size={18} />}
            active={location.pathname.startsWith('/app/kurse')}
          />
        )}
        {!isLocal && (
          <NavLink
            component={Link}
            to="/app/konto"
            label={t.nav.account}
            leftSection={<IconUser size={18} />}
            active={location.pathname === '/app/konto'}
          />
        )}
        <AppShell.Section mt="auto" pt="md">
          <Group gap="xs">
            {!isLocal && (
              <>
                <Anchor component={Link} to={TERMS_PATH} size="xs" c="dimmed">
                  {termsFor(lang).navLabel}
                </Anchor>
                <Anchor component={Link} to="/datenschutz" size="xs" c="dimmed">
                  {t.nav.privacy}
                </Anchor>
                <Anchor component={Link} to="/impressum" size="xs" c="dimmed">
                  {t.nav.imprint}
                </Anchor>
              </>
            )}
            <Anchor component={Link} to={CREDITS_PATH} size="xs" c="dimmed">
              {creditsFor(lang).navLabel}
            </Anchor>
            {!isLocal && (
              <Anchor component="button" type="button" size="xs" c="dimmed" onClick={consent.reopen}>
                {t.nav.cookies}
              </Anchor>
            )}
          </Group>
        </AppShell.Section>
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
        <AppFooter />
        <CookieBanner />
      </AppShell.Main>
    </AppShell>
  )
}
