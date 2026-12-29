import '@fontsource/inter/400.css'
import '@fontsource/inter/600.css'
import '@fontsource/jetbrains-mono/400.css'
import '@mantine/core/styles.css'
import '@mantine/notifications/styles.css'

import { createTheme, Loader, MantineProvider } from '@mantine/core'
import { Notifications } from '@mantine/notifications'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { preferenceColorSchemeManager } from './lib/preferences'
import { Shell } from './components/shell'
import { TermsGate } from './components/terms-gate'
import { CREDITS_PATH } from './i18n/credits'
import { TERMS_PATH } from './i18n/terms'
import { AccountPage } from './pages/account-page'
import { AdminCoursesPage } from './pages/admin-courses-page'
import { FederalDataPage } from './pages/federal-data-page'
import { ConvertPage } from './pages/convert-page'
import { CreditsPage } from './pages/credits-page'
import { CsvPage } from './pages/csv-page'
import { DiagramPage } from './pages/diagram-page'
import { McpPage } from './pages/mcp-page'
import { DataPage } from './pages/data-page'
import { InterlisPage } from './pages/interlis-page'
import { ImprintPage, NotFoundPage, PrivacyPage } from './pages/legal-pages'
import { LinkedDataPage } from './pages/linked-data-page'
import { LoginPage } from './pages/login-page'
import { OgcPage } from './pages/ogc-page'
import { OverviewPage } from './pages/overview-page'
import { SeatPage } from './pages/seat-page'
import { TermsPage } from './pages/terms-page'
import { MddtwrPage } from './pages/mddtwr-page'
import { TransformPage } from './pages/transform-page'
import { ValidatePage } from './pages/validate-page'
import { AuthProvider, useAuth, useIsLocal } from './state/auth-context'
import { ConsentProvider } from './state/consent-context'
import { LanguageProvider } from './state/language-context'

const theme = createTheme({
  primaryColor: 'blue',
  fontFamily: 'Inter, system-ui, sans-serif',
  fontFamilyMonospace: 'JetBrains Mono, ui-monospace, monospace',
  defaultRadius: 'md',
})

// Persist the light/dark choice through the same consent-aware storage as the
// language, so "reject preferences" keeps it per-session instead of forever.
const colorSchemeManager = preferenceColorSchemeManager()

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // A 401 means the session is gone; retrying just delays the redirect.
      retry: (failureCount, error) => {
        const status = (error as { response?: { status?: number } })?.response?.status
        if (status === 401 || status === 403) return false
        return failureCount < 2
      },
      staleTime: 15_000,
    },
  },
})

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <Loader m="xl" />
  if (!user) return <Navigate to="/login" replace />
  // The application opens only with the terms of use accepted in their current
  // version; until then the account sees the dialog and nothing else.
  if (!user.terms_accepted) return <TermsGate />
  return <>{children}</>
}

/** Accounts and courses: the local mode has neither. */
function CourseModeOnly({ children }: { children: React.ReactNode }) {
  return useIsLocal() ? <Navigate to="/app" replace /> : <>{children}</>
}

function SignedOutOnly({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <Loader m="xl" />
  return user ? <Navigate to="/app" replace /> : <>{children}</>
}

function App() {
  return (
    <Routes>
      <Route path="/login" element={<SignedOutOnly><LoginPage /></SignedOutOnly>} />
      <Route path="/datenschutz" element={<PrivacyPage />} />
      <Route path="/impressum" element={<ImprintPage />} />
      <Route path={TERMS_PATH} element={<TermsPage />} />
      <Route path={CREDITS_PATH} element={<CreditsPage />} />
      <Route
        path="/app"
        element={
          <RequireAuth>
            <Shell />
          </RequireAuth>
        }
      >
        <Route index element={<OverviewPage />} />
        <Route path="zugang" element={<SeatPage />} />
        <Route path="konversion" element={<ConvertPage />} />
        <Route path="interlis" element={<InterlisPage />} />
        <Route path="validierung" element={<ValidatePage />} />
        <Route path="modell-diagramm" element={<DiagramPage />} />
        <Route path="transformation" element={<TransformPage />} />
        <Route path="mddtwr" element={<MddtwrPage />} />
        <Route path="csv" element={<CsvPage />} />
        <Route path="linked-data" element={<LinkedDataPage />} />
        <Route path="ogc" element={<OgcPage />} />
        <Route path="daten" element={<DataPage />} />
        <Route path="bundesdaten" element={<FederalDataPage />} />
        <Route path="kurse" element={<CourseModeOnly><AdminCoursesPage /></CourseModeOnly>} />
        <Route path="konto" element={<CourseModeOnly><AccountPage /></CourseModeOnly>} />
        <Route path="mcp" element={<McpPage />} />
      </Route>
      <Route path="/" element={<Navigate to="/app" replace />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <MantineProvider theme={theme} defaultColorScheme="auto" colorSchemeManager={colorSchemeManager}>
      <Notifications />
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <LanguageProvider>
            <AuthProvider>
              <ConsentProvider>
                <App />
              </ConsentProvider>
            </AuthProvider>
          </LanguageProvider>
        </BrowserRouter>
      </QueryClientProvider>
    </MantineProvider>
  </StrictMode>,
)
