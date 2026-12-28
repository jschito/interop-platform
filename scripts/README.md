# 🎓 Interoperability Server Management

Generalisierte Verwaltung von PostgreSQL-Datenbanken, Benutzern und GIS-Daten für Kurse an der ETH Zürich.

## 📁 Projektstruktur

```
interop-platform/
├── .env                          # Admin-Credentials (nicht committen!)
├── scripts/                      # Generalisierte Skripte
│   ├── generate_env_files.py    # Erstellt User-Env-Files aus CSV
│   ├── generate_users.bat       # Erstellt DB-User und Schemas
│   ├── generate_users.sql       # SQL für User-Generierung
│   ├── import_data_to_schema.bat # Importiert GIS-Daten
│   ├── config.env.template      # Template für Kurs-Konfiguration
│   └── README.md                # Diese Datei
│
├── shared_data/                  # Gemeinsame GIS-Daten (nicht redundant)
│   ├── ISOS_V2.ili
│   ├── KGS_PBC_V2_2.ili
│   ├── Katalog_KGS_de.xml
│   ├── Katalog_ISOS_de.xml
│   ├── ISOS_2056/
│   └── KGS_2056/
│
├── courses/                      # Ein Ordner pro Kurs
│   ├── iat25/
│   │   ├── config.env           # Kurs-Konfiguration
│   │   ├── user_credentials.csv # User-Liste
│   │   ├── env_files/           # Generierte User-Env-Files
│   │   ├── logs/                # Import-Logs
│   │   └── data/                # Kurs-spezifische Daten (optional)
│   ├── casris25/
│   └── interop25/
│
└── sql/                          # SQL-Helper-Skripte
    ├── CREATE_DATABASE.sql
    ├── DROP_TABLES_OF_SCHEMA.sql
    └── SELECT_AND_DROP_USERS.sql
```

---

## 🚀 Workflow: Neuen Kurs aufsetzen

### **1. Kurs-Ordner vorbereiten**

```bash
# Ordner erstellen
mkdir courses\mykurs26

# Template kopieren und anpassen
copy scripts\config.env.template courses\mykurs26\config.env
notepad courses\mykurs26\config.env
```

**Wichtige Einstellungen in `config.env`:**
- `COURSE_NAME`: Kursname (z.B. `mykurs26`)
- `USER_PREFIX`: Präfix für Benutzernamen (z.B. `mykurs26_`)
- `USER_COUNT`: Anzahl Benutzer
- `SCHEMA_SUFFIXES`: Schema-Typen (z.B. `kgs,isos,result`)
- Datenpfade: Relativ zu `shared_data/` oder lokal in `data/`

---

### **2. Datenbank-User und Schemas erstellen**

```bash
scripts\generate_users.bat mykurs26
```

Das Skript:
- Erstellt Gruppen-Rolle `mykurs26`
- Erstellt User `mykurs26_01` bis `mykurs26_30` mit **zufälligen Passwörtern**
- Erstellt Schemas `kgs_01`, `isos_01`, `result_01`, ... (je nach `SCHEMA_SUFFIXES`)
- **Exportiert automatisch `courses\mykurs26\user_credentials.csv`** mit allen Usernamen und Passwörtern!

**⚠️ Wichtig:** Du musst die CSV-Datei NICHT manuell erstellen - sie wird automatisch generiert!

---

### **3. Env-Files generieren**

```bash
python scripts\generate_env_files.py --project mykurs26
```

Das erstellt für jeden User (aus `user_credentials.csv`) eine `.env`-Datei in `courses\mykurs26\env_files\`.

**Beispiel-Output:**
```
Schreibe .env Files nach: courses\mykurs26\env_files
  mykurs26_01.env
  mykurs26_02.env
  ...
30 .env files erstellt.
```

---

### **4. GIS-Daten importieren**

Für jeden User und jedes Schema:

```bash
scripts\import_data_to_schema.bat mykurs26 01 kgs
scripts\import_data_to_schema.bat mykurs26 01 isos
```

**Parameter:**
1. `mykurs26` → Projekt-Name
2. `01` → User-Nummer
3. `kgs` → Schema-Typ (`kgs`, `isos`, etc.)

**Logs:** Werden in `courses\mykurs26\logs\` gespeichert.

---

## 📋 Skript-Übersicht

### **`generate_env_files.py`**
Generiert User-Env-Files aus CSV.

```bash
python scripts\generate_env_files.py --project <kursname>
```

**Optionen:**
- `--csv PATH`: Custom CSV-Pfad (Standard: `courses/<kursname>/user_credentials.csv`)
- `--generate-common`: Erstellt auch `config.env`

---

### **`generate_users.bat`**
Erstellt DB-User und Schemas.

```bash
scripts\generate_users.bat <kursname> [admin_user]
```

**Beispiel:**
```bash
scripts\generate_users.bat iat25
```

---

### **`import_data_to_schema.bat`**
Importiert GIS-Daten in ein Schema.

```bash
scripts\import_data_to_schema.bat <kursname> <usernummer> <schema_type>
```

**Beispiel:**
```bash
scripts\import_data_to_schema.bat iat25 05 kgs
```

**Hinweis:** Usernummer automatisch mit führenden Nullen (5 → 05).

---

## 🔧 Troubleshooting

### **Fehler: "Env-Datei nicht gefunden"**
- Prüfen: Wurde `generate_env_files.py` ausgeführt?
- Prüfen: Nummerierung in CSV mit führenden Nullen (01, nicht 1)?

### **Fehler: "KGS_MODEL fehlt"**
- Prüfen: Ist `config.env` vollständig?
- Prüfen: Sind alle Schema-Variablen gesetzt (`KGS_MODEL`, `ISOS_MODEL`, etc.)?

### **Fehler: "CATALOG_XML existiert nicht"**
- Prüfen: Pfad in `config.env` korrekt (relativ zu `shared_data/`)?
- Prüfen: Datei in `shared_data/` vorhanden?

---

## 📦 Env-Files an Studierende verteilen

Die generierten `.env`-Files im Ordner `courses\<kursname>\env_files\` können direkt an Studierende verteilt werden.

**Hinweis:** Passwörter sind im Klartext → sicher übertragen!

---

## 🎯 Vorteile dieser Struktur

✅ **Keine Redundanz**: Daten in `shared_data/`, nicht 3× kopiert  
✅ **Standardnamen**: `user_credentials.csv`, nicht `IAT25_user_credentials.csv`  
✅ **Generisch**: Alle Skripte mit `--project` Parameter wiederverwendbar  
✅ **Skalierbar**: Neuer Kurs = neuer Ordner + `config.env` kopieren  
✅ **Einfach**: Klarer Workflow, dokumentiert  

---

## 📞 Support

Bei Fragen oder Problemen: Issue erstellen oder Joram kontaktieren.

**Happy Teaching! 🎓**

