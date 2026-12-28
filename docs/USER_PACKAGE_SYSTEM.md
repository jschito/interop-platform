# 📦 User Package System - Vollständige Dokumentation

## 🎯 Übersicht

Das System trennt nun klar zwischen **Admin-Tools** und **User-Tools**.

---

## 📂 Struktur

### **Admin-Tools (im Hauptverzeichnis)**

```
interop-platform/
├── README.md                 # Admin-Dokumentation
│
├── scripts/                  # ADMIN-Skripte
│   ├── generate_users.bat           # User + Schemas erstellen
│   ├── setup_database.bat           # DB-Setup (Extensions, Permissions)
│   ├── reset_passwords.bat          # Passwörter zurücksetzen
│   ├── delete_course.bat            # Kurs löschen
│   ├── create_user_package.bat      # ⭐ USER-PAKETE ERSTELLEN
│   ├── generate_env_files.py        # Env-Files generieren
│   ├── import_data_to_schema.bat    # Import-Skript (auch für User)
│   └── ...
│
├── courses/                  # Kurs-Daten (Admin)
│   ├── mykurs26/
│   │   ├── config.env              # Admin-Config
│   │   ├── user_credentials.csv    # Passwörter (GEHEIM!)
│   │   └── env_files/              # Credentials für jeden User
│   │       ├── mykurs26_01.env
│   │       └── ...
│   └── ...
│
├── shared_data/              # GIS-Daten (Quelle)
└── docs/                     # Dokumentation
    ├── USER_README.md               # ⭐ README für Teilnehmer
    ├── USER_config.env.template     # ⭐ Config-Template für User
    └── USER_import_data.bat         # ⭐ Vereinfachtes Import-Skript
```

### **User-Pakete (generiert)**

```
user_packages/
└── mykurs26/
    ├── mykurs26_01.zip       # Individuelles Paket für User 01
    ├── mykurs26_02.zip       # Individuelles Paket für User 02
    └── ...

Jedes ZIP enthält:
mykurs26_01.zip
├── README.md                 # User-Anleitung
├── import_data.bat           # Einfaches Import-Skript
├── config.env                # Muss angepasst werden (Java, ili2pg)
├── credentials.env           # Persönliche DB-Zugangsdaten
├── scripts/
│   └── import_data_to_schema.bat
└── data/                     # GIS-Daten
    ├── ISOS_V2.ili
    ├── KGS_PBC_V2_2.ili
    ├── ISOS_2056/
    └── KGS_2056/
```

---

## 🚀 Workflow für Admin

### **1. Neuen Kurs aufsetzen**

```bash
# 1. Kurs-Ordner erstellen
mkdir courses\workshop2026

# 2. Config kopieren und anpassen
copy scripts\config.env.template courses\workshop2026\config.env
notepad courses\workshop2026\config.env

# 3. User + Schemas erstellen
scripts\generate_users.bat workshop2026

# 4. Database Setup
scripts\setup_database.bat workshop2026

# 5. Env-Files generieren
python scripts\generate_env_files.py --project workshop2026
```

### **2. User-Pakete erstellen**

```bash
# ⭐ Ein Befehl erstellt ALLE User-Pakete!
scripts\create_user_package.bat workshop2026
```

**Output:**
```
user_packages/workshop2026/
├── workshop2026_01.zip
├── workshop2026_02.zip
├── workshop2026_03.zip
└── ...
```

### **3. Pakete verteilen**

- Jeder Teilnehmer bekommt **sein individuelles ZIP**
- Per Email, USB-Stick, Cloud-Speicher, etc.
- Pakete enthalten KEINE Admin-Credentials!

---

## 👤 Workflow für User

### **1. ZIP entpacken**

```
mykurs26_01.zip → mykurs26_01/
```

### **2. config.env anpassen**

**WICHTIGSTER SCHRITT!**

Datei öffnen und Pfade anpassen:

```env
# Finde Java-Pfad mit: where java
JAVA=C:\Program Files\Amazon Corretto\jdk17.0.16_8\bin\java

# Finde ili2pg-Pfad mit:
# dir /s /b "%APPDATA%\QGIS" | findstr ili2pg.*\.jar$
ILI2PG_JAR=C:\Users\MeinName\AppData\...\ili2pg-5.3.1.jar
```

### **3. Daten importieren**

```bash
# KGS importieren
import_data.bat kgs

# ISOS importieren
import_data.bat isos
```

**Fertig!** 🎉

---

## 🎓 Was bekommt der User?

### ✅ **User bekommt:**
- Persönliche `credentials.env` (Username, Password, Schema-Namen)
- Import-Skripte (`import_data.bat`, `import_data_to_schema.bat`)
- GIS-Daten (ISOS, KGS)
- README mit Anleitung
- `config.env` Template zum Anpassen

### ❌ **User bekommt NICHT:**
- Admin-Credentials (`.env`)
- `user_credentials.csv` mit allen Passwörtern
- Admin-Skripte (`generate_users.bat`, `setup_database.bat`, etc.)
- Andere User-Credentials

---

## 📋 Vorteile des Systems

### **Für Admin:**
✅ Ein Befehl erstellt alle User-Pakete  
✅ Klare Trennung Admin/User  
✅ Automatische ZIP-Erstellung  
✅ Jeder User bekommt nur seine Credentials  

### **Für User:**
✅ Einfaches, klares Paket  
✅ Alles in einem ZIP  
✅ Einfacher Import-Befehl  
✅ Klare Anleitung (README.md)  
✅ Muss nur config.env anpassen  

---

## 🔧 Git-Repository

### **Was ist im Repository:**
✅ `scripts/config.env.template` (Admin-Template)  
✅ `docs/USER_config.env.template` (User-Template)  
✅ `docs/USER_README.md` (User-Dokumentation)  
✅ Alle Skripte  

### **Was ist NICHT im Repository:**
❌ `.env` (Admin-Credentials)  
❌ `courses/*/env_files/*.env` (User-Credentials)  
❌ `user_credentials.csv` (Passwörter)  
❌ `user_packages/` (generierte ZIPs)  
❌ `archive/` (alte Versionen)  

---

## 📝 Checkliste für neuen Kurs

- [ ] Kurs-Ordner erstellen
- [ ] `config.env` anpassen (Java, ili2pg, Daten-Pfade)
- [ ] User erstellen (`generate_users.bat`)
- [ ] Database Setup (`setup_database.bat`)
- [ ] Env-Files generieren (`generate_env_files.py`)
- [ ] **User-Pakete erstellen (`create_user_package.bat`)**
- [ ] ZIPs an Teilnehmer verteilen
- [ ] CSV mit Passwörtern sicher aufbewahren!

---

## 🎯 Zusammenfassung

**Ein System, zwei Zielgruppen:**

1. **Admin:** Volle Kontrolle, alle Skripte, erstellt User-Pakete
2. **User:** Einfaches Paket, nur Import-Funktionalität, eigene Credentials

**Klare Trennung durch:**
- Separate Templates (`config.env.template` vs `USER_config.env.template`)
- Separate README (`README.md` vs `USER_README.md`)
- Separate Skripte (`import_data_to_schema.bat` + `USER_import_data.bat`)
- Automatische Package-Erstellung

**Alles bereit für Git und Verteilung!** ✨

