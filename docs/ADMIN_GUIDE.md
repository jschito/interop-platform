# Admin-Handbuch — Kurse führen mit der Lernplattform

Für Kursleitende. Gilt für den Kursmodus (`PLATFORM_MODE=course`); im lokalen Modus gibt es
weder Anmeldung noch Kurse, siehe [CONFIGURATION.md](CONFIGURATION.md). Beschreibt den vollständigen Ablauf von der Kursanlage bis zum Aufräumen
nach dem Kurs.

Rollen in der Anwendung:

| Rolle | Darf |
| --- | --- |
| `admin` | alles, inklusive **Kurse löschen** |
| `instructor` | Kurse anlegen und bearbeiten, Plätze einsehen, Passwörter zurücksetzen, Zugangsdaten exportieren — **nicht** löschen |
| `student` | eigener Platz, eigene Konversionen, eigene Daten |

Die Trennung ist beabsichtigt: das Löschen eines Kurses entfernt Schemas, Rollen und alle
Teilnehmerdaten unwiderruflich und bleibt daher der Administration vorbehalten.

---

## 1. Vor dem Kurs — Kurs anlegen

**Kursverwaltung → Neuer Kurs.** Das Formular verlangt:

| Feld | Bedeutung | Hinweis |
| --- | --- | --- |
| Kurscode | Kleinbuchstaben, z. B. `iat26` | wird **auch als Name der Datenbank-Gruppenrolle** verwendet und ist Teil jedes Benutzernamens (`iat26_01`) — nachträglich nicht änderbar |
| Titel | Anzeigename | frei |
| Plätze | Anzahl Teilnehmende | lieber 2–3 Reserveplätze einplanen |
| Stellen der Nummer | `2` → `iat26_01` | bei mehr als 99 Plätzen `3` |
| Schema-Suffixe | je Suffix ein Schema pro Platz | Standard `kgs`, `isos`, `result`. Laufen zwei Kurse gleichzeitig, brauchen sie verschiedene Suffixe (z. B. `kgs` und `ext_kgs`): die Schemas heissen `<Suffix>_<Platz>` und gehören sonst schon dem anderen Kurs. Die Plattform lehnt einen solchen Kurs mit einem Hinweis ab |
| Beginn / Ende | Kursdaten | bestimmen auch, **wann die Datenbank von aussen erreichbar ist** (siehe unten) |
| Karenztage | wie lange die Zugänge nach Kursende noch gültig sind | Standard 70 — Herbstsemester endet vor Weihnachten, Prüfungen sind im Februar |
| Kursschlüssel | Passwort für die Selbstregistrierung | leer lassen = keine Selbstregistrierung |

Beim Speichern passiert in einem Schritt, was früher `generate_users.bat` und
`setup_database.bat` erledigt haben:

1. Gruppenrolle `iat26` wird angelegt und erhält Zugriff auf die Kursdatenbank.
2. Pro Platz eine Login-Rolle `iat26_01` … mit zufälligem Passwort,
   gültig **bis und mit Kursende + Karenztage** (`VALID UNTIL` = Mitternacht danach,
   Zeitzone Zürich).
3. Pro Platz und Suffix ein Schema (`kgs_01`, `isos_01`, `result_01`), Eigentümerin ist die
   jeweilige Platzrolle.
4. `search_path` der Rolle wird auf ihre eigenen Schemas gesetzt, dazu
   Verbindungslimit und Statement-Timeouts.

> **Die Zugänge laufen von selbst ab.** Nach Kursende + Karenzfrist meldet sich niemand
> mehr an, ohne dass Sie etwas tun müssen. Wer länger arbeiten möchte, braucht ein neues
> Enddatum — legen Sie dafür lieber einen Folgekurs an, als die Frist immer weiter zu
> verlängern.

### Die Kursdaten öffnen und schliessen den Datenbankport

Von **aussen** (QGIS, pgAdmin, `psql`) ist die Datenbank nur erreichbar vom ersten
Kurstag bis und mit dem letzten Tag der Karenzfrist — genau an den Tagen, an denen die
Zugangsdaten gültig sind. An allen anderen Tagen weist der Server neue Verbindungen von
aussen ab; die Seiten der Plattform funktionieren trotzdem. Die Kurskarte zeigt das
Fenster an (*Datenbank von ausserhalb erreichbar: … bis und mit …*), die Teilnehmenden
sehen es auf *Datenbank-Zugang*.

**Kursverwaltung → Bearbeiten** ändert Beginn, Ende, Karenztage, Titel, Registrierung und
Kursschlüssel. Wer Ende oder Karenztage verschiebt, verschiebt damit auch den Ablauf aller
Plätze — in einem Schritt. Kurscode, Anzahl Plätze und Schema-Suffixe bleiben fest.

## 2. Teilnehmende aufnehmen

Zwei Wege — beide funktionieren nebeneinander.

### a) Selbstregistrierung mit Kursschlüssel (empfohlen)

Sie geben im Kurs zwei Angaben bekannt:

```
Adresse:        https://interop.example.org   (die Adresse Ihrer Installation)
Kurscode:       iat26
Kursschlüssel:  <was Sie beim Anlegen gesetzt haben>
```

Ablauf für die Teilnehmenden:

1. *Registrieren* — Name, E-Mail, Passwort (mind. 12 Zeichen), Kurscode, Kursschlüssel.
2. *Datenbank-Zugang* → **Platz beanspruchen**. Der niedrigste freie Platz wird zugeteilt.
3. Auf derselben Seite stehen Host, Port, Datenbank, Benutzername, Passwort, SSL-Modus und
   die Liste der eigenen Schemas — mit Kopierknopf und fertigem `psql`-Befehl.

Vorteile: Sie verteilen keine Passwörter, und jede Person hat ein eigenes Konto, über das
sie ihr Datenbankpasswort jederzeit wieder nachschauen kann.

> Der Kursschlüssel ist ein gemeinsames Geheimnis, kein Einzelpasswort. Geben Sie ihn im
> Kurs mündlich oder über den Lernraum bekannt, nicht öffentlich. Solange er gilt, kann sich
> jede Person mit dem Schlüssel registrieren — die Zahl der Plätze begrenzt den Schaden.
> Nach der Anmeldephase können Sie den Kurs auf **geschlossen** setzen.

### b) Zugangsdaten selbst verteilen

**Kursverwaltung → Zugangsdaten (CSV).** Erzeugt eine Semikolon-getrennte Liste aller
Plätze mit Benutzername, Passwort und Verbindungsangaben — das Gegenstück zum früheren
`user_credentials.csv`, aber on demand erzeugt statt dauerhaft auf der Festplatte.

Sinnvoll, wenn Teilnehmende nur die Datenbank brauchen (reine QGIS-Übung) und sich gar nicht
an der Weboberfläche anmelden sollen.

> Die Datei enthält **alle Passwörter im Klartext**. Der Download wird protokolliert.
> Übertragen Sie sie verschlüsselt (SWITCHdrive, Nextcloud-Freigabe mit Passwort) und
> löschen Sie sie nach dem Kurs.

## 3. Während des Kurses

### Was die Teilnehmenden tun

| Seite | Zweck |
| --- | --- |
| **Datenbank-Zugang** | Verbindungsangaben für QGIS, pgAdmin, psql |
| **Konversion (ogr2ogr)** | Datei hochladen → Zielformat wählen → herunterladen, oder direkt ins eigene PostGIS-Schema schreiben |
| **INTERLIS (ili2pg)** | Schritt 1 Modell als Schema importieren, Schritt 2 Katalog- und Inventardaten laden |
| **Daten & Karte** | eigene Tabellen auf der Karte, Attributtabelle, lesende SQL-Konsole |
| **Konto** | Passwort ändern, Daten exportieren, Konto löschen |

Die Kursdaten stehen unter *INTERLIS* zur Auswahl; niemand muss etwas hochladen. Die beiden
Bundesinventare KGS und ISOS laden Sie dafür **einmal** herunter: Seite **Bundesdaten** →
*Herunterladen*. Danach arbeiten alle mit derselben Ausgabe, bis Sie eine
neue holen. Holen Sie während eines laufenden Kurses keine neue Ausgabe: Zahlen in Übungen und
Lösungen können sich ändern. Der Wissensgraph der Seite *Linked Data* übernimmt eine neue
Ausgabe erst, wenn `bash deploy/kg/load-reference.sh` erneut läuft.

### Verbindung in QGIS

*Layer → Datenquellenverwaltung → PostgreSQL → Neu*, Angaben von der Seite
**Datenbank-Zugang** übernehmen, **SSL-Modus `require`**. Der `search_path` ist
vorkonfiguriert, die eigenen Schemas erscheinen also zuerst.

### Häufige Situationen

| Situation | Vorgehen |
| --- | --- |
| Passwort verloren | Teilnehmende: Seite *Datenbank-Zugang* zeigt es erneut an. Ohne Konto: Kursverwaltung → Platz → **Passwort neu** |
| „permission denied for schema kgs_02“ | Das ist ein fremdes Schema — richtig so. Auf das eigene wechseln |
| Konversion hängt | Auftragsprotokoll auf der jeweiligen Seite lesen; Zeitlimit sind 30 Minuten pro Auftrag |
| Import scheitert am Modell | Modellname exakt schreiben (`KGS_PBC_V2_2`, `ISOS_V2`); eigene `.ili` können hochgeladen werden |
| Jemand kommt später dazu | Solange freie Plätze existieren, einfach registrieren lassen |
| Plätze aufgebraucht | Neuen Kurs mit weiteren Plätzen anlegen (Codes müssen sich unterscheiden) |

### Was Sie im Blick behalten sollten

- **Kursverwaltung → Plätze** zeigt, wer welchen Platz beansprucht hat.
- Ist der Datenbankport aus dem Internet erreichbar, protokolliert der Server jede
  Verbindung. Scans aus dem Internet sind normal; Anmeldeversuche mit fremden Benutzernamen
  ebenfalls — die Rollen existieren nicht und die Versuche laufen ins Leere.

## 4. Nach dem Kurs

1. **Kurs schliessen** — verhindert weitere Registrierungen.
2. **Datenbankzugang von aussen:** nichts zu tun — der Port schliesst sich am Tag nach der
   Karenzfrist von selbst. Für Wartung lässt er sich in der Server-Umgebung festhalten
   (`DB_GATE_MODE`, siehe [DNS_AND_EXPOSURE.md](DNS_AND_EXPOSURE.md) §3).
3. **Nichts weiter tun ist in Ordnung:** Die Rollen laufen nach der Karenzfrist von selbst
   ab, Uploads und Auftragsergebnisse werden nach 30 Tagen automatisch gelöscht.
4. **Kurs löschen** (nur `admin`), wenn die Daten nicht mehr gebraucht werden. Das entfernt
   Schemas, Rollen und alle Inhalte unwiderruflich. Weisen Sie die Teilnehmenden vorher
   darauf hin, damit sie ihre Ergebnisse exportieren können (INTERLIS-Export oder ogr2ogr
   nach GeoPackage).

## 5. Konten verwalten

- **Erstes Administrationskonto** entsteht beim ersten Start aus den Bootstrap-Variablen der
  Umgebung. Danach hat dieser Mechanismus keine Wirkung mehr.
- **Passwort ändern:** *Konto → Passwort ändern*.
- **Weitere Kursleitende:** Die Rolle `instructor` wird zurzeit direkt in der Datenbank
  gesetzt (`UPDATE app_user SET role = 'instructor' WHERE email = …`). Eine Oberfläche dafür
  fehlt noch — siehe offene Punkte in [ARCHITECTURE.md](ARCHITECTURE.md) §9.

## 6. Grenzen, die absichtlich bestehen

- Ein Konto beansprucht **einen Platz pro Kurs**. Ein zweiter Klick gibt denselben Platz
  zurück, keinen neuen.
- Die SQL-Konsole läuft **lesend** und mit der Rolle der jeweiligen Person — sie ist kein
  Weg an den Datenbankberechtigungen vorbei.
- Konversionswerkzeuge laufen mit den Datenbankrechten der aufrufenden Person, nicht mit
  Administrationsrechten. Wer in ein fremdes Schema schreiben will, bekommt einen Fehler von
  PostgreSQL — nicht von der Anwendung.
- Uploads sind auf 512 MB begrenzt, Aufträge auf 30 Minuten.
