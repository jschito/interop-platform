import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

import { LOCALES, MESSAGES, type Lang, type Messages } from '../i18n'
import { loadPreference, savePreference } from '../lib/preferences'

type LanguageState = {
  lang: Lang
  /** The UI text in the current language. */
  t: Messages
  /** BCP 47 locale for dates and numbers. */
  locale: string
  setLang: (lang: Lang) => void
}

const LanguageContext = createContext<LanguageState | null>(null)

function isLang(value: unknown): value is Lang {
  return value === 'de' || value === 'en'
}

/**
 * An explicit choice wins. Otherwise the browser's own preference order decides,
 * taking the first language the platform has; German is the fallback because it
 * is the language the course is taught in.
 */
function initialLanguage(): Lang {
  const stored = loadPreference('language')
  if (isLang(stored)) return stored
  const preferred =
    typeof navigator === 'undefined' ? [] : (navigator.languages ?? [navigator.language])
  for (const tag of preferred) {
    const base = tag.toLowerCase().split('-')[0]
    if (isLang(base)) return base
  }
  return 'de'
}

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLanguage)

  useEffect(() => {
    // Screen readers choose their pronunciation from <html lang>, so it has to
    // follow the UI rather than stay at the German of index.html.
    document.documentElement.lang = lang
    document.title = MESSAGES[lang].meta.title
  }, [lang])

  const setLang = useCallback((next: Lang) => {
    setLangState(next)
    savePreference('language', next)
  }, [])

  const value = useMemo<LanguageState>(
    () => ({ lang, t: MESSAGES[lang], locale: LOCALES[lang], setLang }),
    [lang, setLang],
  )
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}

export function useI18n(): LanguageState {
  const ctx = useContext(LanguageContext)
  if (!ctx) throw new Error('useI18n must be used inside LanguageProvider')
  return ctx
}
