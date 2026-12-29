import type { Lang } from './index'

/** Texts of the federal-data card (page «Federal data») and of the notice on the pages that use the data. */
const de = {
  title: 'Bundesdaten',
  intro:
    'Einige Übungen arbeiten mit zwei Inventaren des Bundes. Sie gehören nicht zur Software: ' +
    'Der Server holt sie einmal vom Geodatendienst des Bundes, prüft sie und stellt sie allen ' +
    'auf dieser Plattform bereit.',
  termsBefore: 'Es gelten die',
  termsLink: 'Nutzungsbedingungen',
  termsAfter: 'des Amtes.',
  isosCommercial: 'Die kommerzielle Nutzung braucht die Bewilligung des Bundesamtes für Kultur.',
  missing: 'noch nicht geladen',
  ready: 'bereit',
  byHand: 'Von Hand abgelegt, Ausgabe unbekannt.',
  release: (date: string) => `Ausgabe vom ${date}`,
  uploaded: 'aus einer hochgeladenen ZIP-Datei',
  installedOn: (date: string) => `geladen am ${date}`,
  errors: (n: number) => (n === 1 ? '1 Validierungsfehler' : `${n} Validierungsfehler`),
  noErrors: 'ohne Validierungsfehler',
  download: 'Herunterladen',
  update: 'Neu herunterladen',
  confirmUpdate:
    'Die geladene Ausgabe durch die aktuelle ersetzen? Zahlen in Übungen und Lösungen können ' +
    'sich dadurch ändern. Die Datenbanken der Kursplätze bleiben, wie sie sind.',
  upload: 'ZIP-Datei hochladen',
  uploadHint: 'Ohne Internetzugang des Servers: dieselbe ZIP-Datei hier hochladen.',
  graph:
    'Die Seite «Linked Data» übernimmt eine neue Ausgabe erst, wenn auf dem Server ' +
    'deploy/kg/load-reference.sh läuft.',
  next:
    'Das Laden legt die Dateien auf der Plattform bereit; in Ihre Datenbank kommen sie damit ' +
    'noch nicht. Das ist der Inhalt der Übung: auf der Seite «INTERLIS (ili2pg)» zuerst das ' +
    'Modell als Schema importieren, dann Katalog und Inventar.',
  noticeTitle: 'Bundesdaten fehlen noch',
  notice: (names: string) => `Auf dieser Plattform noch nicht geladen: ${names}.`,
  noticeStaff: 'Jetzt laden',
  noticeStudent: 'Übungen damit gehen erst, wenn die Kursleitung die Daten geladen hat.',
}

const en: typeof de = {
  title: 'Federal data',
  intro:
    'Some exercises work with two inventories of the Swiss Confederation. They are not part of ' +
    'the software: the server fetches them once from the federal geodata service, checks them ' +
    'and makes them available to everybody on this platform.',
  termsBefore: 'Subject to the',
  termsLink: 'terms of use',
  termsAfter: 'of the office.',
  isosCommercial: 'Commercial use needs the permission of the Federal Office of Culture.',
  missing: 'not loaded yet',
  ready: 'ready',
  byHand: 'Placed there by hand, release unknown.',
  release: (date) => `Release of ${date}`,
  uploaded: 'from an uploaded ZIP file',
  installedOn: (date) => `loaded on ${date}`,
  errors: (n) => (n === 1 ? '1 validation error' : `${n} validation errors`),
  noErrors: 'no validation errors',
  download: 'Download',
  update: 'Download again',
  confirmUpdate:
    'Replace the loaded release with the current one? Numbers in exercises and solutions may ' +
    'change. The databases of the course seats stay as they are.',
  upload: 'Upload ZIP file',
  uploadHint: 'If the server has no internet access: upload the same ZIP file here.',
  graph:
    'The page "Linked Data" takes over a new release only when deploy/kg/load-reference.sh is ' +
    'run on the server.',
  next:
    'Loading makes the files available on the platform; it does not put them into your ' +
    'database. That is what the exercise is about: on the page "INTERLIS (ili2pg)", first ' +
    'import the model as a schema, then the catalogue and the inventory.',
  noticeTitle: 'Federal data is missing',
  notice: (names) => `Not loaded on this platform yet: ${names}.`,
  noticeStaff: 'Load it now',
  noticeStudent: 'Exercises that use it work once your instructor has loaded the data.',
}

export const federalFor = (lang: Lang) => (lang === 'de' ? de : en)
