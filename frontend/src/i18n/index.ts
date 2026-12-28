import { de, type Messages } from './de'
import { en } from './en'

export type Lang = 'de' | 'en'
export type { Messages }

export const MESSAGES: Record<Lang, Messages> = { de, en }

/**
 * Locale for dates and numbers. Swiss German, because the course is Swiss;
 * British English for the English UI, which keeps day-before-month dates.
 */
export const LOCALES: Record<Lang, string> = { de: 'de-CH', en: 'en-GB' }
