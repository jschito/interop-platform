import { Alert, Anchor, Container, List, Loader, Stack, Table, Text, Title } from '@mantine/core'
import { Link } from 'react-router'

import { OperatorNotice } from '../components/operator-notice'
import { siteHost, useOperator } from '../lib/operator'
import { useI18n } from '../state/language-context'

/**
 * Privacy policy and imprint, in German and English. The terms of use are a
 * page of their own (terms-page.tsx).
 *
 * The German version is the legally authoritative one (revFADP first, GDPR where
 * applicable); the English version is a courtesy translation carrying a note to
 * that effect. Both are written against what the application actually does —
 * session cookie only, no third-party requests, retention driven by
 * FILE_RETENTION_DAYS, roles expiring at course end. If the implementation
 * changes, both texts and PRIVACY_POLICY_VERSION in the backend settings must
 * change with it; bumping the version re-opens the consent banner for everyone.
 *
 * Both texts speak for the operator of an instance, and who that is comes from
 * the server's settings (lib/operator.ts) — nobody is named in this file. On an
 * instance without an operator the pages show a notice instead (OperatorNotice).
 * Whoever runs a copy and sets OPERATOR_* adopts these texts as their own: they
 * state, among other things, hosting in Switzerland and the retention periods.
 *
 * Not legal advice — a lawyer's review is still on the to-do list.
 */

/** The operator as the texts below use it, plus the host the page was opened on. */
type Controller = {
  company: string
  formDe: string
  formEn: string
  owner: string
  register: string
  placeDe: string
  placeEn: string
  email: string
  host: string
}

type LegalProps = { controller: Controller }

function useController(): { controller: Controller | null; loading: boolean } {
  const { operator, loading } = useOperator()
  if (!operator) return { controller: null, loading }
  return {
    loading,
    controller: {
      company: operator.name,
      formDe: operator.legal_form_de,
      formEn: operator.legal_form_en,
      owner: operator.owner,
      register: operator.register_no,
      placeDe: operator.place_de,
      placeEn: operator.place_en,
      email: operator.email,
      host: siteHost(),
    },
  }
}

/** Name, form, owner, register number, seat and e-mail; what is not given is left out. */
function ControllerLines({ controller, lang }: LegalProps & { lang: 'de' | 'en' }) {
  const de = lang === 'de'
  const form = de ? controller.formDe : controller.formEn
  return (
    <>
      <strong>{controller.company}</strong>
      {form && ` (${form})`}
      {controller.owner && (
        <>
          <br />
          {de ? 'Inhaber' : 'Owner'}: {controller.owner}
        </>
      )}
      {controller.register && (
        <>
          <br />
          {de ? 'Handelsregister-Nr.' : 'Commercial register no.'}: {controller.register}
        </>
      )}
      <br />
      {de ? controller.placeDe : controller.placeEn}
      <br />
      {de ? 'E-Mail' : 'Email'}:{' '}
      <Anchor href={`mailto:${controller.email}`}>{controller.email}</Anchor>
    </>
  )
}

const LAST_UPDATED_DE = '28. Dezember 2026'
const LAST_UPDATED_EN = '28 December 2026'

function TranslationNote() {
  return (
    <Alert color="gray" variant="light">
      This is a courtesy translation. In case of any discrepancy, the German version prevails —
      switch the language to German (DE) in the header to read the authoritative text.
    </Alert>
  )
}

export function PrivacyPage() {
  const { lang } = useI18n()
  const { controller, loading } = useController()
  if (loading) return <Loader m="xl" />
  if (!controller) {
    return <OperatorNotice title={lang === 'en' ? 'Privacy Policy' : 'Datenschutzerklärung'} />
  }
  return lang === 'en' ? <PrivacyEN controller={controller} /> : <PrivacyDE controller={controller} />
}

export function ImprintPage() {
  const { lang } = useI18n()
  const { controller, loading } = useController()
  if (loading) return <Loader m="xl" />
  if (!controller) return <OperatorNotice title={lang === 'en' ? 'Imprint' : 'Impressum'} />
  return lang === 'en' ? <ImprintEN controller={controller} /> : <ImprintDE controller={controller} />
}

// ================================================================ German

function PrivacyDE({ controller }: LegalProps) {
  return (
    <Container size="md" py="xl">
      <Stack>
        <Title order={2}>Datenschutzerklärung</Title>
        <Text size="sm" c="dimmed">
          Fassung vom {LAST_UPDATED_DE} · gilt für {controller.host}
        </Text>

        <Title order={4}>1. Verantwortlicher</Title>
        <Text>
          Verantwortlich für die Datenbearbeitung auf dieser Plattform ist:
          <br />
          <ControllerLines controller={controller} lang="de" />
        </Text>
        <Text>
          Es gilt das Schweizer Datenschutzgesetz (revDSG); soweit anwendbar zusätzlich die
          EU-Datenschutz-Grundverordnung (DSGVO).
        </Text>

        <Title order={4}>2. Über diese Plattform</Title>
        <Text>
          {controller.host} ist eine <strong>login-basierte Lehrplattform</strong> für
          Kurse zur Interoperabilität von Geodaten. Teilnehmende erhalten einen persönlichen
          Zugang zu einer PostgreSQL/PostGIS-Datenbank, können Geodaten mit ogr2ogr
          konvertieren, INTERLIS-Daten mit ili2pg importieren und exportieren sowie ihre
          eigenen Daten auf einer Karte betrachten. Die Nutzung ist auf Teilnehmende der
          jeweiligen Lehrveranstaltung beschränkt; eine offene Registrierung gibt es nicht.
        </Text>

        <Title order={4}>3. Hosting und Server-Logs</Title>
        <Text>
          Die Plattform wird auf einem <strong>eigenen Server von {controller.company} in
          der Schweiz</strong> betrieben. Es werden keine Inhalte oder Personendaten an
          Dritte oder ins Ausland übermittelt. Beim Zugriff verarbeitet der Server
          automatisch technische Logdaten (IP-Adresse, Zeitstempel, aufgerufene Ressource,
          Browsertyp) für den sicheren und zuverlässigen Betrieb; diese Daten werden nicht
          zur Profilbildung verwendet und nach 30 Tagen gelöscht.
        </Text>

        <Title order={4}>4. Welche Daten wir bearbeiten</Title>
        <Table withTableBorder>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Daten</Table.Th>
              <Table.Th>Zweck</Table.Th>
              <Table.Th>Aufbewahrung</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            <Table.Tr>
              <Table.Td>
                <strong>Kontodaten</strong> — Name, E-Mail-Adresse, Passwort (nur als
                Hash gespeichert), Fassung und Zeitpunkt Ihrer Zustimmung zu den
                Nutzungsbedingungen
              </Table.Td>
              <Table.Td>
                Anmeldung und Zuordnung des Kurszugangs; Nachweis der Zustimmung zu den
                Nutzungsbedingungen
              </Table.Td>
              <Table.Td>bis zur Löschung des Kontos</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Kursplatz</strong> — zugeteilte Datenbankrolle und deren Passwort
                (verschlüsselt gespeichert, damit es Ihnen angezeigt werden kann)
              </Table.Td>
              <Table.Td>Bereitstellung Ihres persönlichen Datenbankzugangs</Table.Td>
              <Table.Td>bis Kursende zzgl. Karenzfrist</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Hochgeladene Dateien</strong> und die von Ihnen erzeugten
                Datenbankinhalte
              </Table.Td>
              <Table.Td>Durchführung der von Ihnen gestarteten Konversionen</Table.Td>
              <Table.Td>30 Tage nach Abschluss des Auftrags</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Auftragsprotokolle</strong> — Zeitpunkt, Werkzeug, Parameter,
                Ausgabe von ogr2ogr bzw. ili2pg
              </Table.Td>
              <Table.Td>Fehlersuche und Nachvollziehbarkeit im Kurs</Table.Td>
              <Table.Td>30 Tage</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Einwilligungsprotokoll</strong> — gewählte Kategorien, Zeitpunkt,
                Fassung dieser Erklärung, gesalzener Hash der IP-Adresse
              </Table.Td>
              <Table.Td>Nachweis der Einwilligung (Art. 7 Abs. 1 DSGVO)</Table.Td>
              <Table.Td>bis zum Widerruf, längstens 2 Jahre</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Administrationsprotokoll</strong> — wer wann einen Kurs angelegt,
                ein Passwort zurückgesetzt oder einen Kurs gelöscht hat
              </Table.Td>
              <Table.Td>Sicherheit und Nachvollziehbarkeit administrativer Eingriffe</Table.Td>
              <Table.Td>bis zur Löschung des Kurses</Table.Td>
            </Table.Tr>
          </Table.Tbody>
        </Table>
        <Text size="sm">
          Die IP-Adresse wird im Einwilligungsprotokoll ausschliesslich als gesalzener Hash
          gespeichert, nie im Klartext.
        </Text>

        <Title order={4}>5. Zwecke und Rechtsgrundlagen</Title>
        <List>
          <List.Item>
            <strong>Durchführung der Lehrveranstaltung</strong> (Konto, Datenbankzugang,
            Konversionen, Datenansichten) — zur Erfüllung des Ausbildungsverhältnisses
            bzw. auf Grundlage Ihrer Teilnahme am Kurs.
          </List.Item>
          <List.Item>
            <strong>Betrieb und Sicherheit</strong> (Server-Logs, Administrationsprotokoll,
            Missbrauchsvermeidung) — berechtigtes Interesse an einem sicheren, zuverlässigen
            Betrieb.
          </List.Item>
          <List.Item>
            <strong>Einwilligungsprotokoll</strong> — rechtliche Verpflichtung zum Nachweis
            der Einwilligung.
          </List.Item>
        </List>
        <Text>
          An den Inhalten Ihrer Übungsdaten als solchen besteht kein Interesse; sie werden
          ausschliesslich verarbeitet, um Ihnen die Plattform bereitzustellen.
        </Text>

        <Title order={4}>6. Cookies</Title>
        <Text>
          Die Plattform setzt ein <strong>technisch notwendiges Sitzungs-Cookie</strong> (
          <code>interop_session</code>), ohne das keine Anmeldung möglich ist. Es dient
          ausschliesslich der Authentifizierung, ist <code>HttpOnly</code> und läuft nach 12
          Stunden ab. Es findet <strong>kein Tracking</strong> statt; es werden keine
          Analyse-, Statistik- oder Werbe-Cookies gesetzt. Ihre Auswahl können Sie jederzeit
          über den Link „Cookies“ in der Fusszeile oder unter „Konto“ ändern.
        </Text>

        <Title order={4}>7. Inhalte Dritter und Kartendienste</Title>
        <Text>
          Schriften, Skripte, Stile und die Kartenbibliothek werden von diesem Server selbst
          ausgeliefert; es werden <strong>keine Tracking-, Analyse- oder Werbedienste</strong>{' '}
          Dritter eingebunden und keine Drittanbieter-Cookies gesetzt.
        </Text>
        <Text>
          Die <strong>Kartenseiten</strong> („Daten &amp; Karte“, „Linked Data“ und „OGC-Web­dienste“)
          laden beim Öffnen eine <strong>Hintergrundkarte von OpenStreetMap</strong>{' '}
          (openstreetmap.org). Auf der Seite „OGC-Webdienste“ werden zusätzlich die
          Kartenebenen der von Ihnen ausgewählten externen Dienste geladen (z. B. von
          swisstopo / geo.admin.ch). Diese Kachel- und Ebenen-Anfragen erfolgen{' '}
          <strong>direkt aus Ihrem Browser</strong> an den jeweiligen Dienst, der dabei Ihre
          IP-Adresse erhält; sie werden nur ausgelöst, wenn Sie eine Karte öffnen. Die
          übrigen Seiten der Plattform funktionieren vollständig ohne solche Anfragen, sodass
          eine Ablehnung nicht notwendiger Cookies die Nutzung nicht einschränkt.
        </Text>
        <Text size="sm" c="dimmed">
          Hinweis: Beim Import von INTERLIS-Modellen kann ili2pg auf Ihre Veranlassung hin
          öffentliche Modellablagen des Bundes (models.interlis.ch, models.geo.admin.ch)
          abfragen. Ebenso werden SPARQL-Abfragen auf der Seite „Linked Data“ auf Ihre
          Veranlassung hin an den öffentlichen Wikidata-Abfragedienst (query.wikidata.org)
          weitergeleitet. Auf der Seite „OGC-Webdienste“ werden ebenso die Beschreibungs- und
          Datenabfragen (GetCapabilities, WFS, WCS) auf Ihre Veranlassung hin an die von Ihnen
          gewählten Dienste weitergeleitet, beschränkt auf eine feste Liste öffentlicher
          Server. Diese Abfragen erfolgen <strong>vom Server aus, nicht von Ihrem
          Browser</strong>; Ihre IP-Adresse wird dabei nicht an Dritte übermittelt.
        </Text>

        <Title order={4}>8. Aufbewahrung und Löschung</Title>
        <Text>
          Kontodaten bestehen, solange Ihr Konto besteht. Uploads und Auftragsergebnisse
          werden 30 Tage nach Abschluss automatisch gelöscht. Die Datenbankrollen der
          Teilnehmenden verlieren nach Kursende zzgl. Karenzfrist automatisch ihre
          Gültigkeit; mit der Löschung eines Kurses werden die zugehörigen Schemas, Rollen
          und Daten unwiderruflich entfernt. Löschen Sie Ihr Konto selbst, werden Konto,
          Uploads und Protokolle unverzüglich entfernt und das Passwort Ihres
          Datenbankzugangs sofort neu gesetzt.
        </Text>

        <Title order={4}>9. Ihre Rechte</Title>
        <List>
          <List.Item>
            <strong>Auskunft und Datenübertragbarkeit:</strong> vollständiger Export aller
            gespeicherten Daten als JSON, direkt unter „Konto“.
          </List.Item>
          <List.Item>
            <strong>Berichtigung und Löschung:</strong> Passwortänderung und Kontolöschung
            ebenfalls unter „Konto“.
          </List.Item>
          <List.Item>
            <strong>Widerruf der Einwilligung:</strong> jederzeit über den Link „Cookies“.
          </List.Item>
          <List.Item>
            <strong>Beschwerde:</strong> bei der zuständigen Aufsichtsbehörde — in der
            Schweiz beim EDÖB, in der EU bei der jeweils zuständigen Datenschutzbehörde.
          </List.Item>
        </List>
        <Text>
          Für alle weiteren Anliegen erreichen Sie uns unter{' '}
          <Anchor href={`mailto:${controller.email}`}>{controller.email}</Anchor>.
        </Text>

        <Title order={4}>10. Datensicherheit</Title>
        <Text>
          Sämtliche Verbindungen sind verschlüsselt (TLS/HTTPS; Datenbankverbindungen
          ausschliesslich über TLS). Passwörter werden gehasht gespeichert (Argon2),
          Datenbank-Zugangsdaten verschlüsselt. Jede teilnehmende Person erhält eine eigene
          Datenbankrolle mit Zugriff ausschliesslich auf die eigenen Schemas; die
          Anwendungsdaten liegen in einer getrennten Datenbank, auf die Teilnehmende keinen
          Zugriff haben. Es werden angemessene technische und organisatorische Massnahmen
          getroffen, um Ihre Daten zu schützen.
        </Text>

        <Title order={4}>11. Änderungen</Title>
        <Text>
          Diese Datenschutzerklärung kann bei Bedarf angepasst werden. Es gilt die zum
          Zeitpunkt Ihres Besuchs veröffentlichte Fassung. Bei wesentlichen Änderungen
          werden Sie erneut um Ihre Einwilligung gebeten.
        </Text>

        <Text size="sm" c="dimmed">
          Stand: {LAST_UPDATED_DE}
        </Text>

        <Anchor component={Link} to="/app">
          Zurück zur Anwendung
        </Anchor>
      </Stack>
    </Container>
  )
}

function ImprintDE({ controller }: LegalProps) {
  return (
    <Container size="md" py="xl">
      <Stack>
        <Title order={2}>Impressum</Title>

        <Title order={4}>Verantwortlich für diese Plattform</Title>
        <Text>
          <ControllerLines controller={controller} lang="de" />
        </Text>

        <Title order={4}>Zweck</Title>
        <Text>
          Diese Plattform dient der Lehre im Bereich Interoperabilität von Geodaten. Sie
          wird für Lehrveranstaltungen bereitgestellt und steht ausschliesslich deren
          Teilnehmenden offen.
        </Text>

        <Title order={4}>Daten Dritter</Title>
        <Text>
          Als Übungsdaten werden öffentliche Bundesinventare verwendet — das Inventar der
          schützenswerten Ortsbilder der Schweiz (ISOS) und das Inventar der
          Kulturgüter von nationaler und regionaler Bedeutung (KGS/PBC). Die Rechte an
          diesen Daten liegen bei den jeweiligen Bundesstellen; es gelten deren
          Nutzungsbedingungen. Die verwendeten INTERLIS-Modelle stammen aus den
          öffentlichen Modellablagen des Bundes.
        </Text>
        <Text>
          Auf der Seite „OGC-Webdienste“ werden darüber hinaus öffentliche Geodienste
          Dritter live abgefragt: <strong>swisstopo</strong> (geo.admin.ch),{' '}
          <strong>geodienste.ch</strong> der Konferenz der kantonalen Geoinformationsstellen,
          das Geoportal des <strong>Kantons Zürich</strong> (Open Government Data) und das{' '}
          <strong>Bundesamt für Kartographie und Geodäsie</strong> (BKG, Deutschland). Die
          Kartenseiten laden zudem eine Hintergrundkarte von{' '}
          <strong>OpenStreetMap</strong>, die Seite „Linked Data“ fragt{' '}
          <strong>Wikidata</strong> ab. Die Rechte an diesen Daten und Diensten liegen bei
          den jeweiligen Stellen; es gelten deren Nutzungsbedingungen. Die Plattform
          speichert diese Daten nicht dauerhaft — Antworten werden für wenige Minuten
          zwischengespeichert und im Übrigen unverändert angezeigt.
        </Text>

        <Title order={4}>Haftungsausschluss / Gewährleistung</Title>
        <Text>
          Diese Plattform wird für Lehr- und Ausbildungszwecke{' '}
          <strong>„wie besehen“ (as is) und ohne jede Gewähr</strong> bereitgestellt. Es wird
          keine Zusicherung für Richtigkeit, Vollständigkeit, Eignung für einen bestimmten
          Zweck oder ununterbrochene Verfügbarkeit gegeben. Die Nutzung erfolgt auf eigene
          Verantwortung und auf eigenes Risiko.
        </Text>
        <Text>
          Der Betreiber haftet ausschliesslich für Absicht und grobe Fahrlässigkeit. Jede
          weitere Haftung für Schäden, die mittelbar oder unmittelbar aus der Nutzung der
          Plattform entstehen, ist ausgeschlossen — insbesondere
          für Datenverluste in den Übungsdatenbanken, für Ergebnisse der Konversions-,
          Import- und Validierungswerkzeuge sowie für Folgen einer vorübergehenden oder
          dauerhaften Nichtverfügbarkeit. Sichern Sie Arbeitsergebnisse, die Sie behalten
          möchten, selbst.
        </Text>
        <Text>
          Die Einzelheiten regeln die{' '}
          <Anchor component={Link} to="/nutzungsbedingungen">
            Nutzungsbedingungen
          </Anchor>
          , denen alle Nutzenden bei der Registrierung zustimmen.
        </Text>

        <Title order={4}>Lizenz und Quellcode</Title>
        <Text>
          Der Quellcode dieser Plattform steht unter der{' '}
          <Anchor href="https://opensource.org/license/mit" target="_blank" rel="noopener noreferrer">
            MIT-Lizenz
          </Anchor>{' '}
          und darf entsprechend genutzt, angepasst und selbst betrieben werden — auch lokal.
          Die MIT-Lizenz enthält denselben Gewährleistungs- und Haftungsausschluss („as is“,
          ohne Gewährleistung). Die als Übungsdaten verwendeten Bundesinventare (ISOS, KGS/PBC)
          und die INTERLIS-Modelle unterliegen den Nutzungsbedingungen der jeweiligen
          Bundesstellen und sind nicht Teil dieser Lizenz.
        </Text>

        <Anchor component={Link} to="/datenschutz">
          Datenschutzerklärung
        </Anchor>
        <Anchor component={Link} to="/app">
          Zurück zur Anwendung
        </Anchor>
      </Stack>
    </Container>
  )
}

// =============================================================== English

function PrivacyEN({ controller }: LegalProps) {
  return (
    <Container size="md" py="xl">
      <Stack>
        <Title order={2}>Privacy Policy</Title>
        <TranslationNote />
        <Text size="sm" c="dimmed">
          Version of {LAST_UPDATED_EN} · applies to {controller.host}
        </Text>

        <Title order={4}>1. Controller</Title>
        <Text>
          The controller for the processing of data on this platform is:
          <br />
          <ControllerLines controller={controller} lang="en" />
        </Text>
        <Text>
          The Swiss Federal Act on Data Protection (revFADP) applies; where applicable, the
          EU General Data Protection Regulation (GDPR) applies in addition.
        </Text>

        <Title order={4}>2. About this platform</Title>
        <Text>
          {controller.host} is a <strong>login-based teaching platform</strong> for
          courses on the interoperability of geodata. Participants receive personal access to
          a PostgreSQL/PostGIS database, can convert geodata with ogr2ogr, import and export
          INTERLIS data with ili2pg, and view their own data on a map. Use is restricted to
          the participants of the respective course; there is no open registration.
        </Text>

        <Title order={4}>3. Hosting and server logs</Title>
        <Text>
          The platform runs on <strong>a dedicated server operated by {controller.company} in
          Switzerland</strong>. No content or personal data is transferred to third parties or
          abroad. On access, the server automatically processes technical log data (IP
          address, timestamp, requested resource, browser type) for secure and reliable
          operation; this data is not used for profiling and is deleted after 30 days.
        </Text>

        <Title order={4}>4. What data we process</Title>
        <Table withTableBorder>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Data</Table.Th>
              <Table.Th>Purpose</Table.Th>
              <Table.Th>Retention</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            <Table.Tr>
              <Table.Td>
                <strong>Account data</strong> — name, email address, password (stored only as
                a hash), the version of the terms of use you agreed to and when
              </Table.Td>
              <Table.Td>
                Sign-in and assignment of course access; proof of your agreement to the terms
                of use
              </Table.Td>
              <Table.Td>until the account is deleted</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Course seat</strong> — the assigned database role and its password
                (stored encrypted so it can be shown to you)
              </Table.Td>
              <Table.Td>Providing your personal database access</Table.Td>
              <Table.Td>until course end plus the grace period</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Uploaded files</strong> and the database content you produce
              </Table.Td>
              <Table.Td>Running the conversions you start</Table.Td>
              <Table.Td>30 days after the job finishes</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Job logs</strong> — time, tool, parameters, output of ogr2ogr or ili2pg
              </Table.Td>
              <Table.Td>Troubleshooting and traceability in the course</Table.Td>
              <Table.Td>30 days</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Consent record</strong> — chosen categories, time, version of this
                policy, salted hash of the IP address
              </Table.Td>
              <Table.Td>Demonstrating consent (Art. 7(1) GDPR)</Table.Td>
              <Table.Td>until withdrawal, at most 2 years</Table.Td>
            </Table.Tr>
            <Table.Tr>
              <Table.Td>
                <strong>Administration log</strong> — who created a course, reset a password
                or deleted a course, and when
              </Table.Td>
              <Table.Td>Security and traceability of administrative actions</Table.Td>
              <Table.Td>until the course is deleted</Table.Td>
            </Table.Tr>
          </Table.Tbody>
        </Table>
        <Text size="sm">
          In the consent record the IP address is stored exclusively as a salted hash, never
          in clear text.
        </Text>

        <Title order={4}>5. Purposes and legal bases</Title>
        <List>
          <List.Item>
            <strong>Running the course</strong> (account, database access, conversions, data
            views) — to perform the training relationship, i.e. on the basis of your
            participation in the course.
          </List.Item>
          <List.Item>
            <strong>Operation and security</strong> (server logs, administration log, abuse
            prevention) — legitimate interest in secure, reliable operation.
          </List.Item>
          <List.Item>
            <strong>Consent record</strong> — legal obligation to demonstrate consent.
          </List.Item>
        </List>
        <Text>
          The content of your exercise data as such is of no interest; it is processed solely
          to provide you with the platform.
        </Text>

        <Title order={4}>6. Cookies</Title>
        <Text>
          The platform sets one <strong>strictly necessary session cookie</strong> (
          <code>interop_session</code>), without which signing in is not possible. It serves
          authentication only, is <code>HttpOnly</code> and expires after 12 hours. There is{' '}
          <strong>no tracking</strong>; no analytics, statistics or advertising cookies are
          set. You can change your choice at any time via the "Cookies" link in the footer or
          under "Account".
        </Text>

        <Title order={4}>7. Third-party content and map services</Title>
        <Text>
          Fonts, scripts, styles and the map library are all served from this server itself;
          <strong> no third-party tracking, analytics or advertising services</strong> are
          embedded and no third-party cookies are set.
        </Text>
        <Text>
          The <strong>map pages</strong> ("Data &amp; map", "Linked Data" and "OGC web
          services") load a <strong>basemap from OpenStreetMap</strong> (openstreetmap.org)
          when opened. On the "OGC web services" page, the map layers of the external services
          you select are additionally loaded (e.g. from swisstopo / geo.admin.ch). These tile
          and layer requests go <strong>directly from your browser</strong> to the respective
          service, which thereby receives your IP address; they are triggered only when you
          open a map. The other pages of the platform work fully without such requests, so
          declining non-essential cookies does not restrict use.
        </Text>
        <Text size="sm" c="dimmed">
          Note: when importing INTERLIS models, ili2pg may — at your instruction — query the
          Swiss federal model repositories (models.interlis.ch, models.geo.admin.ch).
          Likewise, SPARQL queries on the "Linked Data" page are — at your instruction —
          forwarded to the public Wikidata Query Service (query.wikidata.org). On the "OGC web
          services" page, description and data requests (GetCapabilities, WFS, WCS) are
          forwarded in the same way to the services you select, restricted to a fixed list of
          public servers. These queries are made <strong>from the server, not from your
          browser</strong>; your IP address is not transmitted to third parties.
        </Text>

        <Title order={4}>8. Retention and deletion</Title>
        <Text>
          Account data exists for as long as your account exists. Uploads and job outputs are
          deleted automatically 30 days after they finish. Participants' database roles expire
          automatically after course end plus the grace period; deleting a course
          irreversibly removes the associated schemas, roles and data. If you delete your own
          account, the account, uploads and logs are removed without delay and your database
          access password is reset immediately.
        </Text>

        <Title order={4}>9. Your rights</Title>
        <List>
          <List.Item>
            <strong>Access and portability:</strong> a full export of all stored data as JSON,
            directly under "Account".
          </List.Item>
          <List.Item>
            <strong>Rectification and erasure:</strong> password change and account deletion,
            also under "Account".
          </List.Item>
          <List.Item>
            <strong>Withdrawal of consent:</strong> at any time via the "Cookies" link.
          </List.Item>
          <List.Item>
            <strong>Complaint:</strong> to the competent supervisory authority — in
            Switzerland the FDPIC, in the EU the respective data protection authority.
          </List.Item>
        </List>
        <Text>
          For any other matters you can reach us at{' '}
          <Anchor href={`mailto:${controller.email}`}>{controller.email}</Anchor>.
        </Text>

        <Title order={4}>10. Data security</Title>
        <Text>
          All connections are encrypted (TLS/HTTPS; database connections exclusively over
          TLS). Passwords are stored hashed (Argon2), database credentials encrypted. Each
          participant receives their own database role with access exclusively to their own
          schemas; the application data lives in a separate database to which participants
          have no access. Appropriate technical and organisational measures are taken to
          protect your data.
        </Text>

        <Title order={4}>11. Changes</Title>
        <Text>
          This privacy policy may be adapted as needed. The version published at the time of
          your visit applies. For material changes you will be asked for your consent again.
        </Text>

        <Text size="sm" c="dimmed">
          As of: {LAST_UPDATED_EN}
        </Text>

        <Anchor component={Link} to="/app">
          Back to the application
        </Anchor>
      </Stack>
    </Container>
  )
}

function ImprintEN({ controller }: LegalProps) {
  return (
    <Container size="md" py="xl">
      <Stack>
        <Title order={2}>Imprint</Title>
        <TranslationNote />

        <Title order={4}>Responsible for this platform</Title>
        <Text>
          <ControllerLines controller={controller} lang="en" />
        </Text>

        <Title order={4}>Purpose</Title>
        <Text>
          This platform serves teaching in the field of geodata interoperability. It is
          provided for courses and is open exclusively to their participants.
        </Text>

        <Title order={4}>Third-party data</Title>
        <Text>
          The exercise data used are public federal inventories — the Federal Inventory of
          Swiss Heritage Sites (ISOS) and the Inventory of Cultural Property of National and
          Regional Importance (KGS/PBC). The rights to this data lie with the respective
          federal offices; their terms of use apply. The INTERLIS models used come from the
          public federal model repositories.
        </Text>
        <Text>
          The "OGC web services" page additionally queries public third-party geoservices
          live: <strong>swisstopo</strong> (geo.admin.ch), <strong>geodienste.ch</strong> of
          the Conference of Cantonal Geoinformation Offices, the geoportal of the{' '}
          <strong>Canton of Zurich</strong> (open government data) and the{' '}
          <strong>German Federal Agency for Cartography and Geodesy</strong> (BKG). The map
          pages also load a basemap from <strong>OpenStreetMap</strong>, and the "Linked
          Data" page queries <strong>Wikidata</strong>. The rights to this data and to these
          services lie with the respective bodies; their terms of use apply. The platform
          does not store this data permanently — responses are cached for a few minutes and
          otherwise shown unchanged.
        </Text>

        <Title order={4}>Disclaimer / warranty</Title>
        <Text>
          This platform is provided for teaching and training purposes{' '}
          <strong>"as is" and without any warranty</strong>. No assurance is given as to
          correctness, completeness, fitness for a particular purpose or uninterrupted
          availability. Use is at your own responsibility and at your own risk.
        </Text>
        <Text>
          The operator is liable solely for intent and gross negligence. Any further
          liability for damage arising directly or indirectly from use of the platform is
          excluded — in particular for data loss in the
          exercise databases, for the results of the conversion, import and validation tools,
          and for the consequences of temporary or permanent unavailability. Save any work you
          want to keep yourself.
        </Text>
        <Text>
          The details are set out in the{' '}
          <Anchor component={Link} to="/nutzungsbedingungen">
            terms of use
          </Anchor>
          , which every user agrees to on registering.
        </Text>

        <Title order={4}>Licence and source code</Title>
        <Text>
          The source code of this platform is available under the{' '}
          <Anchor href="https://opensource.org/license/mit" target="_blank" rel="noopener noreferrer">
            MIT licence
          </Anchor>{' '}
          and may be used, adapted and self-hosted accordingly — including locally. The MIT
          licence contains the same warranty and liability disclaimer ("as is", without
          warranty). The federal inventories used as exercise data (ISOS, KGS/PBC) and the
          INTERLIS models are subject to the terms of use of the respective federal offices
          and are not part of this licence.
        </Text>

        <Anchor component={Link} to="/datenschutz">
          Privacy Policy
        </Anchor>
        <Anchor component={Link} to="/app">
          Back to the application
        </Anchor>
      </Stack>
    </Container>
  )
}

export function NotFoundPage() {
  const { t } = useI18n()
  return (
    <Container size="sm" py={80}>
      <Stack align="center">
        <Title order={2}>{t.notFound.title}</Title>
        <Anchor component={Link} to="/app">
          {t.notFound.back}
        </Anchor>
      </Stack>
    </Container>
  )
}
