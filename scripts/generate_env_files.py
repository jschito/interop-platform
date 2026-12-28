#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Generate minimal .env files from a CSV with columns: username,password
Writes one <username>.env to courses/<project>/env_files/ subdirectory.

- DBSCHEMA is derived from username suffix:
  e.g. iat25_30 -> kgs_30, iat25_01 -> kgs_01

Usage:
  python scripts/generate_env_files.py --project iat25

Optional:
  --csv PATH                  # Custom CSV path (default: courses/<project>/user_credentials.csv)
  --dbhost db.example.org     # Override DBHOST
  --dbport 5432               # Override DBPORT
  --dbname interoperability   # Override DBNAME
  --generate-common           # Generate config.env with shared settings
"""

from __future__ import annotations
import argparse
import csv
from pathlib import Path
import re
import sys
from datetime import datetime

def parse_env_file(env_path: Path) -> dict:
    """
    Parse a .env file (KEY=VALUE, possibly quoted) into a dictionary.
    Ignores comments and blank lines.
    """
    env_vars = {}
    if not env_path.exists():
        return env_vars
    with env_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"')  # Remove surrounding quotes if present
            env_vars[key] = value
    return env_vars

def load_config_env(project_folder: Path) -> dict:
    """Load config.env from the project folder."""
    config_env_path = project_folder / "config.env"
    return parse_env_file(config_env_path)

def get_defaults_from_config(config_env_vars: dict) -> dict:
    """Extract default values from config.env variables."""
    return {
        "DBHOST": config_env_vars.get("DBHOST"),
        "DBPORT": config_env_vars.get("DBPORT"),
        "DBNAME": config_env_vars.get("DBNAME"),
        "JAVA": config_env_vars.get("JAVA", None),
        "ILI2PG_JAR": config_env_vars.get("ILI2PG_JAR", None),
    }

def get_course_config(config_env_vars: dict, project_name: str) -> dict:
    """Extract course configuration from config.env variables."""
    return {
        "COURSE_NAME": config_env_vars.get("COURSE_NAME", project_name.lower()),
        "USER_PREFIX": config_env_vars.get("USER_PREFIX", f"{project_name.lower()}_"),
        "USER_COUNT": config_env_vars.get("USER_COUNT", "30"),
        "USER_PAD": config_env_vars.get("USER_PAD", "2"),
        "SCHEMA_SUFFIXES": config_env_vars.get("SCHEMA_SUFFIXES", "kgs,isos,result"),
    }

HEADER_COMMENT = """# Auto-generiert am {ts}
# Profil: {username}
# Inhalt: nur noetige Variablen fuer DB-Verbindung und Schema
# Bitte NICHT committen (Passwoerter)!
"""

CONFIG_HEADER_COMMENT = """# Auto-generiert am {ts}
# Kurs-Konfiguration für {course_name}
# Gemeinsame Einstellungen für alle Benutzer
"""

def sanitize_filename(name: str) -> str:
    # Windows-sicherer Dateiname
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name.strip()) or "user"

def write_env_file(target_dir: Path, username: str, password: str, course_config: dict) -> Path:
    """Write individual user env file with user-specific settings only."""
    out_path = target_dir / f"{sanitize_filename(username)}.env"

    # Parse schema suffixes from config.env
    schema_suffixes = course_config.get("SCHEMA_SUFFIXES", "kgs,isos,result").split(",")
    schema_suffixes = [s.strip() for s in schema_suffixes if s.strip()]

    # Build schema variables for each suffix
    schema_vars = {}
    user_number_match = re.search(r"_(\d{2})$", username)
    if not user_number_match:
        raise ValueError(f"Kann Nummer aus Username nicht extrahieren: {username!r}")
    user_number = user_number_match.group(1)
    for suffix in schema_suffixes:
        var_name = f"{suffix.upper()}_SCHEMA"
        schema_vars[var_name] = f"{suffix}_{user_number}"

    # Only user-specific settings
    user_settings = dict(schema_vars)
    user_settings["DBUSR"] = username
    user_settings["DBPWD"] = password

    lines = [HEADER_COMMENT.format(ts=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), username=username).rstrip()]
    for key in sorted(user_settings.keys()):
        lines.append(f"{key}={user_settings[key]}")

    content = "\n".join(lines) + "\n"
    out_path.write_text(content, encoding="utf-8", newline="\n")
    return out_path

def write_config_env(target_dir: Path, defaults: dict, course_config: dict, all_config_vars: dict) -> Path:
    """Write config.env with all shared settings."""
    out_path = target_dir / "config.env"

    course_name = course_config.get("COURSE_NAME", "course")
    lines = [CONFIG_HEADER_COMMENT.format(
        ts=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        course_name=course_name.upper()
    ).rstrip()]

    # Write all variables from the source config.env
    for key, value in sorted(all_config_vars.items()):
        if value is not None:
            lines.append(f"{key}={value}")

    content = "\n".join(lines) + "\n"
    out_path.write_text(content, encoding="utf-8", newline="\n")
    return out_path

def main() -> int:
    ap = argparse.ArgumentParser(description="Generate minimal .env files from CSV (username,password).")
    ap.add_argument("--project", required=True, help="Projekt-Name (z.B. iat25, casris25, interop25)")
    ap.add_argument("--csv", help="Pfad zur CSV (Standard: courses/<project>/user_credentials.csv)")
    ap.add_argument("--dbhost", help="Override fuer DBHOST")
    ap.add_argument("--dbport", help="Override fuer DBPORT")
    ap.add_argument("--dbname", help="Override fuer DBNAME")
    ap.add_argument("--generate-common", action="store_true", help="Generiere config.env und reduziere Redundanz")
    args = ap.parse_args()

    # Determine project folder
    script_dir = Path(__file__).parent
    root_dir = script_dir.parent
    project_folder = root_dir / "courses" / args.project.lower()

    if not project_folder.exists():
        print(f"Projekt-Ordner nicht gefunden: {project_folder}", file=sys.stderr)
        print(f"Erstelle Ordner: {project_folder}")
        project_folder.mkdir(parents=True, exist_ok=True)

    # Determine CSV path
    if args.csv:
        csv_path = Path(args.csv).expanduser()
    else:
        csv_path = project_folder / "user_credentials.csv"

    if not csv_path.exists():
        print(f"CSV nicht gefunden: {csv_path}", file=sys.stderr)
        return 1

    # Determine output directory: courses/<project>/env_files/
    out_dir = project_folder / "env_files"
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Schreibe .env Files nach: {out_dir}")

    # Load config.env if it exists
    config_env_vars = load_config_env(project_folder)
    defaults = get_defaults_from_config(config_env_vars)
    course_config = get_course_config(config_env_vars, args.project)

    # Override defaults with command-line arguments
    if args.dbhost:
        defaults["DBHOST"] = args.dbhost
        config_env_vars["DBHOST"] = args.dbhost
    if args.dbport:
        defaults["DBPORT"] = str(args.dbport)
        config_env_vars["DBPORT"] = str(args.dbport)
    if args.dbname:
        defaults["DBNAME"] = args.dbname
        config_env_vars["DBNAME"] = args.dbname

    if args.generate_common:
        config_path = write_config_env(project_folder, defaults, course_config, config_env_vars)
        print(f"Config geschrieben nach: {config_path}")

    created = 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"username", "password"}

        if not set(reader.fieldnames or []) >= required:
            missing = required - set(reader.fieldnames or [])
            print(f"CSV fehlt Spalten: {', '.join(missing)}", file=sys.stderr)
            return 1

        for row in reader:
            username = row["username"].strip()
            password = row["password"].strip()
            if not username or not password:
                print(f"Zeile übersprungen - leerer Username oder Passwort: {row}")
                continue

            try:
                out_path = write_env_file(out_dir, username, password, course_config)
                print(f"  {out_path.name}")
                created += 1
            except Exception as e:
                print(f"Fehler bei {username}: {e}", file=sys.stderr)

    print(f"{created} .env files erstellt.")
    return 0

if __name__ == "__main__":
    sys.exit(main())

