import type { MantineColorScheme, MantineColorSchemeManager } from '@mantine/core'

/**
 * Storage for the 'preferences' consent category: language and colour scheme.
 *
 * With consent, a choice is remembered in localStorage across visits. Without
 * it, the choice still applies — it is kept in sessionStorage and forgotten
 * when the tab closes. Declining therefore costs a visitor one click per visit,
 * never a feature, which is what the banner promises.
 *
 * Every access is wrapped: storage throws in some private-browsing modes, and
 * a preference is never worth an error.
 */

/** Where consent-context keeps the decision. Read here so this module needs no React. */
export const CONSENT_STORAGE_KEY = 'interop.consent.v1'

const KEYS = {
  language: 'interop.lang',
  colorScheme: 'interop.color-scheme',
} as const

export type PreferenceName = keyof typeof KEYS

export function preferencesAllowed(): boolean {
  try {
    const raw = localStorage.getItem(CONSENT_STORAGE_KEY)
    if (!raw) return false
    const stored = JSON.parse(raw) as { categories?: Record<string, boolean> }
    return stored.categories?.preferences === true
  } catch {
    return false
  }
}

export function loadPreference(name: PreferenceName): string | null {
  try {
    return localStorage.getItem(KEYS[name]) ?? sessionStorage.getItem(KEYS[name])
  } catch {
    return null
  }
}

export function savePreference(name: PreferenceName, value: string): void {
  try {
    const [keep, drop] = preferencesAllowed()
      ? [localStorage, sessionStorage]
      : [sessionStorage, localStorage]
    keep.setItem(KEYS[name], value)
    drop.removeItem(KEYS[name])
  } catch {
    // See the module comment: the choice still applies for this page view.
  }
}

/**
 * Called whenever the consent decision changes: moves stored preferences into
 * the store the decision allows. Withdrawing consent therefore deletes the
 * persistent copy at once, rather than leaving it until the next write.
 */
export function applyPreferenceConsent(allowed: boolean): void {
  try {
    const [target, source] = allowed
      ? [localStorage, sessionStorage]
      : [sessionStorage, localStorage]
    for (const key of Object.values(KEYS)) {
      const value = source.getItem(key)
      if (value !== null) target.setItem(key, value)
      source.removeItem(key)
    }
  } catch {
    // Nothing to move if storage is unavailable.
  }
}

function isColorScheme(value: string | null): value is MantineColorScheme {
  return value === 'light' || value === 'dark' || value === 'auto'
}

/** Mantine's colour-scheme persistence, routed through the consent rule above. */
export function preferenceColorSchemeManager(): MantineColorSchemeManager {
  return {
    get: (defaultValue) => {
      const stored = loadPreference('colorScheme')
      return isColorScheme(stored) ? stored : defaultValue
    },
    set: (value) => savePreference('colorScheme', value),
    subscribe: () => undefined,
    unsubscribe: () => undefined,
    clear: () => {
      try {
        localStorage.removeItem(KEYS.colorScheme)
        sessionStorage.removeItem(KEYS.colorScheme)
      } catch {
        // Nothing stored.
      }
    },
  }
}
