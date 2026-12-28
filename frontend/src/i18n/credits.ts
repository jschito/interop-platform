import type { Lang } from './index'
import { creditsDe, type CreditsMessages } from './credits.de'
import { creditsEn } from './credits.en'

/** Path of the public acknowledgements page; German like /datenschutz and /impressum. */
export const CREDITS_PATH = '/danksagung'

/** Where the source code is published. */
export const SOURCE_URL = 'https://github.com/jschito/interop-platform'

/** Where a missing or wrong attribution is reported, and everything else about the software. */
export const ISSUES_URL = `${SOURCE_URL}/issues`

/**
 * The publications behind the semantic transformation, in the language they
 * were written in — the same list in both interface languages. The short forms
 * in the code ("Staub 2009", "Fichtinger 2011", …) refer to these.
 */
export const LITERATURE: { text: string; url?: string }[] = [
  {
    text:
      'Staub, P. (2009): Über das Potenzial und die Grenzen der semantischen Interoperabilität von ' +
      'Geodaten – ein operationelles Verfahren zur Nutzung verteilter Systeme in ' +
      'Geodaten-Infrastrukturen. Diss. ETH Nr. 18201, ETH Zürich.',
    url: 'https://ethz.ch/content/dam/ethz/special-interest/baug/igp/igp-dam/documents/PhD_Theses/102.pdf',
  },
  {
    text:
      'Fichtinger, A. (2011): Semantische Transformation im Kontext von INSPIRE – dargestellt am ' +
      'Beispiel der grenzüberschreitenden Bodenseeregion. Dissertation, Technische Universität ' +
      'München.',
  },
  {
    text:
      'Kutzner, T. (2016): Geospatial Data Modelling and Model-driven Transformation of Geospatial ' +
      'Data based on UML Profiles. Dissertation, Technische Universität München.',
  },
  {
    text:
      'Donaubauer, A.; Straub, F.; Schilcher, M. (2007): mdWFS: A Concept of Web-enabling Semantic ' +
      'Transformation. 10th AGILE International Conference on Geographic Information Science, ' +
      'Aalborg.',
  },
  {
    text:
      'Donaubauer, A.; Kutzner, T.; Gnägi, H. R.; Henrich, S.; Fichtinger, A. (2010): Webbasierte ' +
      'Modelltransformation in der Geoinformatik. Modellierung 2010, Gesellschaft für Informatik, ' +
      '269–284.',
  },
  {
    text:
      'Staub, P.; Gnägi, H. R.; Morf, A. (2008): Semantic Interoperability through the Definition of ' +
      'Conceptual Model Transformations. Transactions in GIS 12(2), 193–207.',
  },
  {
    text:
      'Carosio, A.; Schilcher, M.; Donaubauer, A.; Morf, A.; Staub, P.; Straub, F. (2006, 2007): ' +
      'Projekt mdWFS, Phase I und Phase II – Abschlussberichte. BKG und swisstopo.',
  },
  {
    text:
      'Schilcher, M.; Donaubauer, A.; Carosio, A.; Fichtinger, A.; Henrich, S.; Staub, P.; Kutzner, ' +
      'T. (2008): Projekt mdWFS, Phase III – Abschlussbericht. Bundesamt für Kartographie und ' +
      'Geodäsie.',
  },
  {
    text: 'Eisenhut, C. (2010): INTERLIS 2 – GML 3.2 Mapping. www.interlis.ch.',
  },
]

/** The acknowledgements in the given language. */
export function creditsFor(lang: Lang): CreditsMessages {
  return lang === 'en' ? creditsEn : creditsDe
}
