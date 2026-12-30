# 📦 Workshop GIS Data Import

## Was ist das?

Dieses Package enthält alles, was Sie brauchen um GIS-Daten (KGS und ISOS) in Ihre persönliche PostgreSQL-Datenbank zu importieren.

---

## 📋 Voraussetzungen

### Software die installiert sein muss:

1. **Java JDK 17 oder höher**
   - Download: https://adoptium.net/ oder https://aws.amazon.com/corretto/
   - Nach Installation: `java -version` in CMD testen

2. **ili2pg** (enthalten in QGIS ModelBaker ODER separate Installation)
   - Option A: QGIS installieren (empfohlen) - ili2pg ist automatisch dabei
   - Option B: ili2pg separat von https://github.com/claeis/ili2db/releases herunterladen

---

## 🚀 Quick Start

### Schritt 1: Pfade anpassen

**WICHTIG: Dies ist der wichtigste Schritt!**

Öffnen Sie die Datei `config.env` in einem Texteditor und passen Sie die folgenden Zeilen an:

```env
# ======================== Tool-Pfade ========================
# DIESE PFADE MÜSSEN SIE ANPASSEN!

# Java: Finden Sie Ihren Pfad mit: where java
JAVA=C:\Program Files\Amazon Corretto\jdk17.0.16_8\bin\java

# ili2pg: Finden Sie Ihren Pfad mit:
# dir /s /b "%APPDATA%\QGIS" | findstr ili2pg.*\.jar$
ILI2PG_JAR=C:\Users\IhrName\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\QgisModelBaker\libs\modelbaker\iliwrapper\bin\ili2pg-5.3.1\ili2pg-5.3.1.jar
```

**Hilfe beim Finden der Pfade:**

```batch
# Java-Pfad finden:
where java
# Ausgabe z.B.: C:\Program Files\Amazon Corretto\jdk17.0.16_8\bin\java.exe
# → Verwenden Sie den Pfad OHNE .exe!

# ili2pg-Pfad finden:
dir /s /b "%APPDATA%\QGIS" | findstr ili2pg.*\.jar$
# → Kopieren Sie den kompletten Pfad
```

---

### Schritt 2: Daten importieren

Öffnen Sie die Kommandozeile (CMD) im Paket-Ordner und führen Sie aus:

```batch
# KGS-Daten importieren
import_data.bat kgs

# ISOS-Daten importieren
import_data.bat isos
```

**Das war's!** ✅

---

## 📁 Was ist in diesem Package?

```
workshop_package/
├── README.md              # Diese Datei
├── import_data.bat        # Haupt-Import-Skript (vereinfacht)
├── config.env             # MUSS ANGEPASST WERDEN!
├── credentials.env        # Ihre persönlichen DB-Zugangsdaten
│
├── scripts/
│   └── import_data_to_schema.bat  # Internes Import-Skript
│
└── data/                  # GIS-Daten
    ├── ISOS_V2.ili
    ├── KGS_PBC_V2_2.ili
    ├── bundesinventar.../
    └── kulturgueter.../
```

---

## 🔧 Was wird importiert?

### KGS (Kulturgüterschutz)
- Modell: KGS_PBC_V2_2
- Katalog: Klassifizierungen und Kategorien
- Inventar: Schützenswerte Kulturgüter in der Schweiz
- Ziel-Schema: `kgs_XX` (XX = Ihre Nummer)

### ISOS (Bundesinventar schützenswerter Ortsbilder)
- Modell: ISOS_V2
- Katalog: Bewertungskategorien
- Inventar: Schützenswerte Ortsbilder
- Ziel-Schema: `isos_XX` (XX = Ihre Nummer)

---

## 📝 Ihre Zugangsdaten

Die Datei `credentials.env` enthält Ihre persönlichen Zugangsdaten:

```env
USER=workshopXX_YY
PASSWORD=...
HOST=db.example.org
PORT=5432
DATABASE=interoperability
KGS_SCHEMA=kgs_YY
ISOS_SCHEMA=isos_YY
RESULT_SCHEMA=result_YY
```

**⚠️ WICHTIG:** Teilen Sie diese Datei mit NIEMANDEM!

---

## 🛠️ Troubleshooting

### Fehler: "The system cannot find the path specified"
→ Java oder ili2pg Pfad in `config.env` ist falsch  
→ Lösung: Siehe Schritt 1 oben

### Fehler: "permission denied for table t_ili2db_settings"
→ Datenbank-Setup fehlt (nur bei erster Verwendung)  
→ Kontaktieren Sie den Kursleiter

### Fehler: "Unable to access jarfile"
→ `ILI2PG_JAR` Pfad in `config.env` ist falsch  
→ Führen Sie den Suchbefehl aus (siehe Schritt 1)

### Import dauert sehr lange
→ Das ist normal! KGS und ISOS sind große Datensätze  
→ KGS: ca. 5-10 Minuten  
→ ISOS: ca. 3-5 Minuten

---

## 📊 Nach dem Import: Daten in QGIS anzeigen

1. QGIS öffnen
2. "Layer" → "Layer hinzufügen" → "PostGIS-Layer hinzufügen"
3. "Neu" klicken und Verbindung erstellen:
   - Name: Workshop DB
   - Host: db.example.org
   - Port: 5432
   - Datenbank: interoperability
   - Benutzername: (aus credentials.env)
   - Passwort: (aus credentials.env)
4. "Verbinden" klicken
5. Schema auswählen (z.B. `kgs_01`)
6. Tabellen auswählen und hinzufügen

---

## ❓ Fragen?

Kontaktieren Sie Ihren Kursleiter oder schauen Sie in die Workshop-Unterlagen.

---

**Viel Erfolg!** 🎓

