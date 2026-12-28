/**
 * Nutzungsbedingungen der Plattform — die massgebende, deutsche Fassung — und die
 * Texte der beiden Stellen, an denen ihnen zugestimmt wird (Registrierung und der
 * Dialog nach der Anmeldung). Eigene Datei wie mcp/transform/mddtwr, damit die
 * Seite ihre Texte mitbringt.
 *
 * Die Bedingungen sind gegen das geschrieben, was die Plattform tatsächlich tut,
 * und auf die AGB für Kurse und Workshops abgestimmt (deren Ziffern 5.1 und 12.4
 * hierher verweisen). Ändert sich der Inhalt, müssen terms.en.ts und TERMS_VERSION
 * in den Backend-Einstellungen mitziehen: die neue Version legt die Bedingungen
 * allen Konten bei der nächsten Anmeldung erneut zur Zustimmung vor.
 *
 * Wer der Betreiber ist, steht nicht in dieser Datei: {host}, {operator} und {seat}
 * füllt fillTerms() aus den Einstellungen des Servers (lib/operator.ts). Ohne
 * Betreiber gibt es keine Nutzungsbedingungen, und niemand wird danach gefragt.
 *
 * Keine Rechtsberatung — die Prüfung durch eine Anwältin oder einen Anwalt steht
 * noch aus, zusammen mit den AGB.
 */

export type TermsClause = {
  no: string
  text: string
  /** Aufzählung unter der Ziffer, z. B. die untersagten Handlungen. */
  items?: string[]
}

export type TermsSection = {
  no: string
  title: string
  clauses: TermsClause[]
}

export type TermsMessages = {
  navLabel: string
  title: string
  subtitle: string
  updated: string
  translationNote: string | null
  backToApp: string
  backToLogin: string
  privacyLink: string
  imprintLink: string
  /** Checkbox bei der Registrierung: Text vor dem Link, Linktext, Text danach. */
  accept: { before: string; link: string; after: string }
  gate: {
    title: string
    intro: string
    summaryTitle: string
    summary: string[]
    readFull: string
    confirm: string
    logout: string
    failed: string
  }
  sections: TermsSection[]
}

export const termsDe: TermsMessages = {
  navLabel: 'Nutzungsbedingungen',
  title: 'Nutzungsbedingungen',
  subtitle: 'Fassung vom 28. Dezember 2026 · gilt für {host}',
  updated: 'Stand: 28. Dezember 2026',
  translationNote: null,
  backToApp: 'Zurück zur Anwendung',
  backToLogin: 'Zur Anmeldung',
  privacyLink: 'Datenschutzerklärung',
  imprintLink: 'Impressum',
  accept: {
    before: 'Ich habe die ',
    link: 'Nutzungsbedingungen',
    after: ' gelesen und bin damit einverstanden.',
  },
  gate: {
    title: 'Nutzungsbedingungen',
    intro:
      'Für diese Plattform gelten Nutzungsbedingungen in der Fassung vom 28. Dezember 2026. ' +
      'Bitte lesen Sie sie und bestätigen Sie, dass Sie einverstanden sind — danach geht es ' +
      'weiter.',
    summaryTitle: 'Das Wichtigste in Kürze',
    summary: [
      'Die Plattform ist eine Übungsumgebung. Vertrauliche Daten und besonders schützenswerte ' +
        'Personendaten gehören nicht hinein.',
      'Sie wird ohne Gewähr bereitgestellt. Der Betreiber haftet nur für Absicht und grobe ' +
        'Fahrlässigkeit – nicht für Datenverlust und nicht für die Ergebnisse der Werkzeuge.',
      'Der Zugang ist persönlich und endet nach dem Kurs. Sichern Sie selbst, was Sie behalten ' +
        'wollen.',
      'Was Sie mit der Plattform tun, was Sie hochladen und was Sie mit den Ergebnissen ' +
        'anfangen, verantworten Sie selbst.',
    ],
    readFull: 'Vollständige Nutzungsbedingungen lesen',
    confirm: 'Zustimmen und weiter',
    logout: 'Abmelden',
    failed: 'Die Zustimmung konnte nicht gespeichert werden. Bitte versuchen Sie es erneut.',
  },
  sections: [
    {
      no: '1',
      title: 'Geltungsbereich',
      clauses: [
        {
          no: '1.1',
          text:
            'Diese Nutzungsbedingungen regeln die Nutzung der Lernplattform {host} ' +
            'mit allen ihren Funktionen (nachfolgend «Plattform»): das Konto, den persönlichen ' +
            'Datenbankzugang, die Werkzeuge für Konversion, Import, Validierung und ' +
            'Transformation, die Datenansichten und den MCP-Zugang. Betreiber ist {operator} ' +
            '(nachfolgend «Betreiber»); die vollständigen Angaben stehen im Impressum.',
        },
        {
          no: '1.2',
          text:
            'Sie gelten für alle Personen, die ein Konto auf der Plattform haben (nachfolgend ' +
            '«Nutzende»), gleich ob der Zugang im Rahmen einer Lehrveranstaltung einer Hochschule ' +
            'oder eines Kurses des Betreibers besteht.',
        },
        {
          no: '1.3',
          text:
            'Mit der Registrierung, oder wenn sie diese Nutzungsbedingungen in der Plattform ' +
            'bestätigen, erklären sich die Nutzenden mit ihnen einverstanden. Ohne Zustimmung ist ' +
            'keine Nutzung möglich.',
        },
        {
          no: '1.4',
          text:
            'Für Kurse des Betreibers gelten zusätzlich dessen Allgemeine Geschäftsbedingungen ' +
            'für Kurse und Workshops und der jeweilige Kursvertrag; für die Nutzung der Plattform ' +
            'gehen diese Nutzungsbedingungen vor. Bei Lehrveranstaltungen einer Hochschule ' +
            'bleiben deren Reglemente vorbehalten; das Verhältnis zwischen den Nutzenden und der ' +
            'Hochschule ist nicht Gegenstand dieser Nutzungsbedingungen.',
        },
      ],
    },
    {
      no: '2',
      title: 'Konto und Zugang',
      clauses: [
        {
          no: '2.1',
          text:
            'Ein Konto kann nur mit dem Kurscode und dem Kursschlüssel einer Lehrveranstaltung ' +
            'oder eines Kurses eröffnet werden. Ein Anspruch auf ein Konto oder auf einen ' +
            'Kursplatz besteht nicht.',
        },
        {
          no: '2.2',
          text:
            'Konto, Datenbankzugang und MCP-Tokens sind persönlich. Die Nutzenden halten ihre ' +
            'Zugangsdaten geheim, geben sie nicht weiter und melden dem Betreiber unverzüglich, ' +
            'wenn sie einen Missbrauch vermuten. Was über ein Konto geschieht, wird der Person ' +
            'zugerechnet, der es gehört.',
        },
        {
          no: '2.3',
          text:
            'Der Kursplatz und der Datenbankzugang enden mit dem Kursende zuzüglich der ' +
            'Karenzfrist; die Plattform zeigt das Datum beim Kursplatz an. Mit der Löschung des ' +
            'Kurses werden die zugehörigen Datenbankschemas und ihre Inhalte unwiderruflich ' +
            'entfernt. Hochgeladene Dateien und die Ergebnisse von Aufträgen werden nach der Frist ' +
            'gelöscht, die die Datenschutzerklärung nennt.',
        },
        {
          no: '2.4',
          text: 'Die Nutzenden können ihr Konto jederzeit unter «Konto» löschen.',
        },
      ],
    },
    {
      no: '3',
      title: 'Zweck der Plattform',
      clauses: [
        {
          no: '3.1',
          text:
            'Die Plattform ist eine Lehr- und Übungsumgebung. Sie ist nicht für den produktiven ' +
            'Einsatz bestimmt und ersetzt weder ein Fachsystem noch eine Datenablage oder ein ' +
            'Archiv.',
        },
        {
          no: '3.2',
          text:
            'Auf die Plattform gehören nur Daten, die zum Üben gebraucht werden. Vertrauliche ' +
            'oder geheime Daten, besonders schützenswerte Personendaten und Daten, für deren ' +
            'Verwendung die Rechte fehlen, dürfen weder hochgeladen noch in die Datenbank ' +
            'geschrieben werden.',
        },
        {
          no: '3.3',
          text:
            'Was die Werkzeuge der Plattform liefern — Konversionen, Importe und Exporte, ' +
            'Validierungsberichte, Transformationen, Diagramme sowie Antworten von Sprachmodellen ' +
            'über den MCP-Zugang —, sind Übungsergebnisse. Wer sie ausserhalb des Kurses ' +
            'verwendet, prüft sie vorher selbst. Namentlich ist ein Validierungsbericht der ' +
            'Plattform keine amtliche Prüfung und kein Nachweis gegenüber einer Behörde.',
        },
        {
          no: '3.4',
          text:
            'Die Nutzenden sichern Arbeitsergebnisse, die sie behalten wollen, selbst und ' +
            'rechtzeitig vor dem Ende des Kursplatzes.',
        },
      ],
    },
    {
      no: '4',
      title: 'Zulässige Nutzung',
      clauses: [
        {
          no: '4.1',
          text:
            'Die Nutzenden verwenden die Plattform für die Lehrveranstaltung oder den Kurs, für ' +
            'den sie den Zugang erhalten haben, und für das eigene Lernen.',
        },
        {
          no: '4.2',
          text: 'Untersagt ist namentlich,',
          items: [
            'auf Daten, Schemas oder Konten anderer zuzugreifen oder es zu versuchen;',
            'Sicherheitsvorkehrungen und technische Grenzen (Verbindungs- und Zeitlimiten, ' +
              'Speichergrenzen, Beschränkungen der Abfragen) zu umgehen;',
            'die Plattform übermässig zu belasten, namentlich durch automatisierte ' +
              'Massenabfragen, oder über sie eigene Dienste für Dritte zu betreiben;',
            'rechtswidrige Inhalte oder Schadsoftware hochzuladen oder zu verbreiten;',
            'die Weiterleitung von Abfragen an Dienste Dritter (Ziffer 6.2) für Massenabfragen ' +
              'oder für Angriffe auf diese Dienste zu verwenden;',
            'den Zugang Dritten zu überlassen oder ihn gewerblich zu verwerten.',
          ],
        },
        {
          no: '4.3',
          text:
            'Wer eine Sicherheitslücke findet, meldet sie dem Betreiber und nutzt sie nicht aus.',
        },
      ],
    },
    {
      no: '5',
      title: 'Inhalte der Nutzenden',
      clauses: [
        {
          no: '5.1',
          text:
            'Die Rechte an den Daten, die die Nutzenden hochladen oder erzeugen, bleiben bei ' +
            'ihnen oder bei den jeweiligen Rechteinhabern. Der Betreiber speichert und ' +
            'verarbeitet diese Daten nur, soweit es für den Betrieb der Plattform und die ' +
            'Durchführung des Kurses nötig ist.',
        },
        {
          no: '5.2',
          text:
            'Die Nutzenden sind dafür verantwortlich, dass sie ihre Daten auf der Plattform ' +
            'verwenden dürfen. Erheben Dritte wegen solcher Daten Ansprüche gegen den Betreiber, ' +
            'stellen die Nutzenden ihn davon frei.',
        },
        {
          no: '5.3',
          text:
            'Der Betreiber kann als Administrator der Datenbank die Inhalte der Übungsschemas ' +
            'einsehen. Er tut dies nur, soweit es für den Betrieb, die Fehlersuche und die ' +
            'Betreuung im Kurs nötig ist.',
        },
        {
          no: '5.4',
          text:
            'Der Betreiber darf Inhalte entfernen, die gegen diese Nutzungsbedingungen oder gegen ' +
            'das Gesetz verstossen.',
        },
      ],
    },
    {
      no: '6',
      title: 'Daten, Dienste und Material Dritter',
      clauses: [
        {
          no: '6.1',
          text:
            'Die Übungsdaten (namentlich die Bundesinventare ISOS und KGS) und die ' +
            'INTERLIS-Modelle unterstehen den Nutzungsbedingungen der Stellen, die sie ' +
            'herausgeben.',
        },
        {
          no: '6.2',
          text:
            'Auf Veranlassung der Nutzenden fragt die Plattform öffentliche Dienste Dritter ab ' +
            '(z. B. Geodienste von Bund und Kantonen, OpenStreetMap, Wikidata, Modellablagen). ' +
            'Für diese Dienste gelten deren Nutzungsbedingungen. Für ihre Verfügbarkeit, ihre ' +
            'Inhalte und für Änderungen haftet der Betreiber nicht.',
        },
        {
          no: '6.3',
          text:
            'Aufgaben, Beispielmodelle, Beispieldaten und Musterlösungen eines Kurses ' +
            '(nachfolgend «Kursmaterial») sind urheberrechtlich geschützt. Die Nutzenden dürfen ' +
            'sie für das eigene Lernen verwenden. Weitergabe und Veröffentlichung sind nur ' +
            'erlaubt, soweit das Kursmaterial unter einer Lizenz steht, die das gestattet, oder ' +
            'der Rechteinhaber zustimmt.',
        },
        {
          no: '6.4',
          text:
            'Der Quellcode der Plattform steht unter der MIT-Lizenz. Diese Nutzungsbedingungen ' +
            'gelten für die vom Betreiber betriebene Plattform, nicht für Kopien, die andere mit ' +
            'dem Quellcode selbst betreiben.',
        },
      ],
    },
    {
      no: '7',
      title: 'MCP-Zugang und Sprachmodelle',
      clauses: [
        {
          no: '7.1',
          text:
            'Über den MCP-Zugang können die Nutzenden ein Chat-Programm oder ein Sprachmodell mit ' +
            'den Werkzeugen der Plattform verbinden. Das Token dazu ist persönlich (Ziffer 2.2).',
        },
        {
          no: '7.2',
          text:
            'Wer ein Programm oder einen Dienst eines Dritten verbindet, übermittelt diesem die ' +
            'Abfragen und deren Ergebnisse. Dafür gelten die Bedingungen dieses Dritten; die ' +
            'Verantwortung liegt bei den Nutzenden.',
        },
        {
          no: '7.3',
          text:
            'Antworten von Sprachmodellen können falsch oder unvollständig sein. Der Betreiber ' +
            'übernimmt für sie keine Gewähr.',
        },
      ],
    },
    {
      no: '8',
      title: 'Verfügbarkeit und Änderungen der Plattform',
      clauses: [
        {
          no: '8.1',
          text:
            'Der Betreiber sichert keine bestimmte Verfügbarkeit zu. Die Plattform kann wegen ' +
            'Wartung, Störungen oder aus Sicherheitsgründen jederzeit unterbrochen werden; dabei ' +
            'können Daten verloren gehen. Ein Anspruch auf Unterstützung besteht nach diesen ' +
            'Nutzungsbedingungen nicht.',
        },
        {
          no: '8.2',
          text:
            'Der Betreiber kann Funktionen ändern, einschränken oder einstellen. Stellt er die ' +
            'Plattform ein, kündigt er das nach Möglichkeit so früh an, dass die Nutzenden ihre ' +
            'Arbeitsergebnisse sichern können.',
        },
      ],
    },
    {
      no: '9',
      title: 'Sperrung',
      clauses: [
        {
          no: '9.1',
          text:
            'Verstossen Nutzende gegen diese Nutzungsbedingungen oder besteht ein begründeter ' +
            'Verdacht darauf, kann der Betreiber den Zugang ohne Vorankündigung vorübergehend ' +
            'oder dauerhaft sperren und die betroffenen Inhalte entfernen.',
        },
        {
          no: '9.2',
          text:
            'Ansprüche aus einem Kursvertrag mit dem Betreiber richten sich nach diesem Vertrag.',
        },
      ],
    },
    {
      no: '10',
      title: 'Gewährleistung und Haftung',
      clauses: [
        {
          no: '10.1',
          text:
            'Die Plattform wird «wie besehen» zur Verfügung gestellt. Der Betreiber übernimmt ' +
            'keine Gewähr für Richtigkeit, Vollständigkeit, Eignung für einen bestimmten Zweck ' +
            'oder ununterbrochene Verfügbarkeit.',
        },
        {
          no: '10.2',
          text:
            'Der Betreiber haftet ausschliesslich für Schäden, die er absichtlich oder ' +
            'grobfahrlässig verursacht. Jede weitere Haftung, namentlich für leichte ' +
            'Fahrlässigkeit und für Hilfspersonen, ist ausgeschlossen. Dieser Ausschluss gilt ' +
            'nicht für Personenschäden.',
        },
        {
          no: '10.3',
          text:
            'Im gleichen Umfang ausgeschlossen ist namentlich die Haftung für den Verlust oder ' +
            'die Beschädigung von Daten, für die Ergebnisse der Werkzeuge der Plattform und deren ' +
            'Verwendung, für Unterbrüche und die Einstellung der Plattform, für Dienste Dritter ' +
            'sowie für indirekte Schäden und Folgeschäden wie entgangenen Gewinn.',
        },
        {
          no: '10.4',
          text:
            'Besteht der Zugang im Rahmen eines Kurses des Betreibers, gilt zusätzlich die ' +
            'Haftungsbeschränkung seiner Allgemeinen Geschäftsbedingungen für Kurse und Workshops.',
        },
        {
          no: '10.5',
          text:
            'Die Nutzenden haften dem Betreiber für Schäden, die sie durch einen Verstoss gegen ' +
            'diese Nutzungsbedingungen schuldhaft verursachen.',
        },
        {
          no: '10.6',
          text:
            'Die Nutzenden verwenden die Plattform in eigener Verantwortung. Für das, was sie ' +
            'mit der Plattform tun, für die Inhalte, die sie hochladen, erzeugen oder ' +
            'weitergeben, und für die Verwendung der Ergebnisse ausserhalb der Plattform sind ' +
            'allein sie verantwortlich. Der Betreiber prüft diese Inhalte und Ergebnisse nicht; ' +
            'seine Haftung dafür ist im Umfang von Ziffer 10.2 ausgeschlossen.',
        },
        {
          no: '10.7',
          text:
            'Erheben Dritte gegen den Betreiber Ansprüche, die auf die Nutzung der Plattform ' +
            'durch Nutzende zurückgehen — namentlich wegen ihrer Inhalte, wegen eines ' +
            'Verstosses gegen diese Nutzungsbedingungen oder gegen das Gesetz oder wegen der ' +
            'Verwendung von Ergebnissen —, stellen die betreffenden Nutzenden den Betreiber von ' +
            'diesen Ansprüchen frei und ersetzen ihm die angemessenen Kosten der ' +
            'Rechtsverteidigung.',
        },
      ],
    },
    {
      no: '11',
      title: 'Datenschutz',
      clauses: [
        {
          no: '11.1',
          text:
            'Wie der Betreiber Personendaten bearbeitet, beschreibt die Datenschutzerklärung der ' +
            'Plattform. Sie ist auf jeder Seite über den Link «Datenschutz» erreichbar.',
        },
      ],
    },
    {
      no: '12',
      title: 'Änderungen dieser Nutzungsbedingungen',
      clauses: [
        {
          no: '12.1',
          text:
            'Der Betreiber kann diese Nutzungsbedingungen anpassen. Wesentliche Änderungen legt ' +
            'die Plattform den Nutzenden bei der nächsten Anmeldung zur Zustimmung vor. Wer nicht ' +
            'zustimmt, kann die Plattform nicht weiter nutzen und sein Konto löschen.',
        },
      ],
    },
    {
      no: '13',
      title: 'Schlussbestimmungen',
      clauses: [
        {
          no: '13.1',
          text:
            'Sollte eine Bestimmung dieser Nutzungsbedingungen unwirksam sein, bleibt die ' +
            'Gültigkeit der übrigen Bestimmungen unberührt.',
        },
        {
          no: '13.2',
          text: 'Es gilt schweizerisches Recht.',
        },
        {
          no: '13.3',
          text: 'Gerichtsstand ist {seat}.',
        },
        {
          no: '13.4',
          text: 'Massgebend ist die deutsche Fassung dieser Nutzungsbedingungen.',
        },
      ],
    },
  ],
}
