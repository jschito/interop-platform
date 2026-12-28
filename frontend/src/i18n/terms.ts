import type { Operator } from '../lib/operator'
import type { Lang } from './index'
import { termsDe, type TermsMessages } from './terms.de'
import { termsEn } from './terms.en'

/** Path of the public terms page; German like /datenschutz and /impressum. */
export const TERMS_PATH = '/nutzungsbedingungen'

/**
 * The terms with the operator filled in. The text names nobody: `{host}`,
 * `{operator}` and `{seat}` stand where the instance and whoever runs it belong.
 */
export function fillTerms(tx: TermsMessages, operator: Operator, host: string, lang: Lang): TermsMessages {
  const seat = lang === 'en' ? operator.place_en : operator.place_de
  const values: Record<string, string> = {
    host,
    operator: [operator.name, operator.owner, seat].filter(Boolean).join(', '),
    seat,
  }
  const fill = (text: string) => text.replace(/\{(host|operator|seat)\}/g, (_, key: string) => values[key])
  return {
    ...tx,
    subtitle: fill(tx.subtitle),
    sections: tx.sections.map((section) => ({
      ...section,
      clauses: section.clauses.map((clause) => ({
        ...clause,
        text: fill(clause.text),
        items: clause.items?.map(fill),
      })),
    })),
  }
}

/** The terms of use and the texts around their acceptance, in the given language. */
export function termsFor(lang: Lang): TermsMessages {
  return lang === 'en' ? termsEn : termsDe
}
