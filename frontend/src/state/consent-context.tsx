import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

import { api, type CookieCategory } from '../lib/api'
import { useIsLocal } from './auth-context'

const STORAGE_KEY = 'interop.consent.v1'
const LOCAL_CATEGORIES: Record<string, boolean> = { necessary: true, preferences: true }

export type ConsentState = {
  categories: Record<string, boolean>
  policyVersion: string | null
  /** True until the visitor has decided — the banner is shown while it is true. */
  pending: boolean
  available: CookieCategory[]
  accept: (categories: Record<string, boolean>) => Promise<void>
  acceptAll: () => Promise<void>
  rejectOptional: () => Promise<void>
  reopen: () => void
  allows: (key: string) => boolean
}

type Stored = { categories: Record<string, boolean>; policyVersion: string; anonId: string }

const ConsentContext = createContext<ConsentState | null>(null)

function readStored(): Stored | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as Stored) : null
  } catch {
    return null
  }
}

function anonId(existing: string | undefined): string {
  return existing ?? crypto.randomUUID()
}

export function ConsentProvider({ children }: { children: React.ReactNode }) {
  const [available, setAvailable] = useState<CookieCategory[]>([])
  const [policyVersion, setPolicyVersion] = useState<string | null>(null)
  const [stored, setStored] = useState<Stored | null>(() => readStored())
  const [reopened, setReopened] = useState(false)

  useEffect(() => {
    api
      .get<{ policy_version: string; categories: CookieCategory[] }>('/legal/cookie-categories')
      .then((r) => {
        setAvailable(r.data.categories)
        setPolicyVersion(r.data.policy_version)
      })
      .catch(() => undefined)
  }, [])

  // A new policy version invalidates the old decision — the banner comes back
  // rather than silently carrying consent forward to terms nobody has seen.
  const outdated = Boolean(policyVersion && stored && stored.policyVersion !== policyVersion)
  const isLocal = useIsLocal()
  // In the local mode there is no provider who would have to ask.
  const pending = !isLocal && (reopened || !stored || outdated)

  // Language and colours stay in the owner's own browser; keep them without asking.
  // lib/preferences.ts reads the decision from there. 'local' is no policy version, so
  // the banner does appear once the same installation is switched to the course mode.
  useEffect(() => {
    if (!isLocal) return
    const own: Stored = { categories: LOCAL_CATEGORIES, policyVersion: 'local', anonId: anonId(undefined) }
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(own))
    } catch {
      // Storage unavailable: the choices apply until the tab closes.
    }
  }, [isLocal])

  const persist = useCallback(
    async (categories: Record<string, boolean>) => {
      const next: Stored = {
        categories: { ...categories, necessary: true },
        policyVersion: policyVersion ?? 'unknown',
        anonId: anonId(stored?.anonId),
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
      setStored(next)
      setReopened(false)
      // Server-side record so the decision can be demonstrated later (Art. 7 DSGVO).
      // A failure here must not block the UI: the local decision still applies.
      await api
        .post('/legal/consent', { categories: next.categories, anon_id: next.anonId })
        .catch(() => undefined)
    },
    [policyVersion, stored],
  )

  const value = useMemo<ConsentState>(() => {
    const categories = isLocal ? LOCAL_CATEGORIES : (stored?.categories ?? { necessary: true })
    return {
      categories,
      policyVersion,
      pending,
      available,
      accept: persist,
      acceptAll: () =>
        persist(Object.fromEntries(available.map((c) => [c.key, true]))),
      rejectOptional: () =>
        persist(Object.fromEntries(available.map((c) => [c.key, c.required]))),
      reopen: () => setReopened(true),
      allows: (key: string) => Boolean(categories[key]),
    }
  }, [isLocal, stored, policyVersion, pending, available, persist])

  return <ConsentContext.Provider value={value}>{children}</ConsentContext.Provider>
}

export function useConsent(): ConsentState {
  const ctx = useContext(ConsentContext)
  if (!ctx) throw new Error('useConsent must be used inside ConsentProvider')
  return ctx
}
