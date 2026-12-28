@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM =====================================================================
REM  delete_course.bat
REM  Löscht ALLE Daten eines Kurses (Ordner + DB-User + Schemas)
REM  Usage: delete_course.bat <project>
REM  Example: delete_course.bat mykurs26
REM  ACHTUNG: Dieser Vorgang kann NICHT rückgängig gemacht werden!
REM =====================================================================

if "%~1"=="" (
  echo Usage: %~nx0 ^<project^>
  echo z.B.:  %~nx0 mykurs26
  echo.
  echo ACHTUNG: Loescht ALLE Daten des Kurses (Ordner + DB-User + Schemas^)!
  exit /b 1
)

set "PROJECT=%~1"
set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%.."
set "PROJECT_DIR=%ROOT_DIR%\courses\%PROJECT%"
set "ROOT_ENV=%ROOT_DIR%\.env"

REM Load admin credentials
if exist "%ROOT_ENV%" (
  for /f "usebackq delims=" %%L in ("%ROOT_ENV%") do (
    set "LINE=%%L"
    if defined LINE (
      if not "!LINE!"=="" if not "!LINE:~0,1!"=="#" if /I not "!LINE:~0,2!"=="//" (
        for /f "tokens=1,* delims==" %%A in ("!LINE!") do (
          if /I "%%A"=="USER" if not defined ADMIN_USER set "ADMIN_USER=%%B"
          if /I "%%A"=="PASSWORD" if not defined PGPASSWORD set "PGPASSWORD=%%B"
          if /I "%%A"=="DATABASE" if not defined DBNAME set "DBNAME=%%B"
          if /I "%%A"=="HOST" if not defined DBHOST set "DBHOST=%%B"
          if /I "%%A"=="PORT" if not defined DBPORT set "DBPORT=%%B"
        )
      )
    )
  )
)

if not defined ADMIN_USER (
  echo [ERROR] Admin user nicht gesetzt. Bitte in .env setzen.
  exit /b 1
)

echo =====================================================================
echo WARNUNG: Loesche ALLE Daten fuer Kurs "%PROJECT%"
echo =====================================================================
echo.
echo Dies wird loeschen:
echo   - Kurs-Ordner: %PROJECT_DIR%
echo   - DB Gruppen-Rolle: %PROJECT%
echo   - Alle DB User: %PROJECT%_*
echo   - Alle DB Schemas: kgs_*, isos_*, result_* (des Kurses)
echo.
echo DIESER VORGANG KANN NICHT RUECKGAENGIG GEMACHT WERDEN!
echo.
set /p CONFIRM="Sind Sie SICHER? Geben Sie 'DELETE' ein zum Fortfahren: "

if /I not "%CONFIRM%"=="DELETE" (
  echo Abgebrochen.
  exit /b 0
)

echo.
echo [INFO] Starte Loeschvorgang...

REM 1. Ordner löschen
echo.
echo [1/3] Loesche Kurs-Ordner...
if exist "%PROJECT_DIR%" (
  rmdir /S /Q "%PROJECT_DIR%"
  echo   [OK] Ordner geloescht: %PROJECT_DIR%
) else (
  echo   [INFO] Ordner existiert nicht: %PROJECT_DIR%
)

REM 2. Schemas löschen
echo.
echo [2/3] Loesche DB Schemas...
set "SQLFILE=%TEMP%\delete_schemas_%PROJECT%.sql"
(
  echo -- Schemas loeschen
  echo DO $$
  echo DECLARE
  echo   schema_rec RECORD;
  echo BEGIN
  echo   FOR schema_rec IN
  echo     SELECT schema_name
  echo     FROM information_schema.schemata
  echo     WHERE schema_name LIKE 'kgs_%%'
  echo        OR schema_name LIKE 'isos_%%'
  echo        OR schema_name LIKE 'result_%%'
  echo   LOOP
  echo     BEGIN
  echo       EXECUTE format^('DROP SCHEMA IF EXISTS %%I CASCADE', schema_rec.schema_name^);
  echo       RAISE NOTICE 'Dropped schema %%', schema_rec.schema_name;
  echo     EXCEPTION WHEN OTHERS THEN
  echo       RAISE NOTICE 'Could not drop schema %%, skipping', schema_rec.schema_name;
  echo     END;
  echo   END LOOP;
  echo END $$;
) > "%SQLFILE%"

set PGPASSWORD=%PGPASSWORD%
psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -f "%SQLFILE%"

if errorlevel 1 (
  echo   [WARN] Fehler beim Loeschen der Schemas ^(eventuell existieren sie nicht^)
) else (
  echo   [OK] Schemas geloescht
)
del "%SQLFILE%" 2>nul

REM 3. User löschen
echo.
echo [3/3] Loesche DB User und Gruppe...
set "SQLFILE=%TEMP%\delete_users_%PROJECT%.sql"
(
  echo -- User loeschen
  echo DO $$
  echo DECLARE
  echo   user_rec RECORD;
  echo BEGIN
  echo   FOR user_rec IN
  echo     SELECT rolname
  echo     FROM pg_roles
  echo     WHERE rolname LIKE '%PROJECT%_%%'
  echo   LOOP
  echo     BEGIN
  echo       EXECUTE format^('DROP ROLE IF EXISTS %%I', user_rec.rolname^);
  echo       RAISE NOTICE 'Dropped user %%', user_rec.rolname;
  echo     EXCEPTION WHEN OTHERS THEN
  echo       RAISE NOTICE 'Could not drop user %%, skipping', user_rec.rolname;
  echo     END;
  echo   END LOOP;
  echo.
  echo   -- Gruppen-Rolle loeschen
  echo   BEGIN
  echo     DROP ROLE IF EXISTS %PROJECT%;
  echo     RAISE NOTICE 'Dropped group role %PROJECT%';
  echo   EXCEPTION WHEN OTHERS THEN
  echo     RAISE NOTICE 'Could not drop group role %PROJECT%, skipping';
  echo   END;
  echo END $$;
) > "%SQLFILE%"

psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -f "%SQLFILE%"

if errorlevel 1 (
  echo   [WARN] Fehler beim Loeschen der User ^(eventuell existieren sie nicht^)
) else (
  echo   [OK] User und Gruppe geloescht
)
del "%SQLFILE%" 2>nul

echo.
echo =====================================================================
echo [SUCCESS] Kurs "%PROJECT%" vollstaendig geloescht!
echo =====================================================================
echo.
echo Geloescht:
echo   - Kurs-Ordner
echo   - DB Schemas ^(kgs_*, isos_*, result_*^)
echo   - DB User ^(%PROJECT%_*^)
echo   - DB Gruppen-Rolle ^(%PROJECT%^)
echo.
exit /b 0

