@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM =====================================================================
REM  reset_passwords.bat
REM  Setzt Passwörter für bestehende User zurück und erstellt neues CSV
REM  Usage: reset_passwords.bat <project>
REM  Example: reset_passwords.bat mykurs26
REM =====================================================================

if "%~1"=="" (
  echo Usage: %~nx0 ^<project^>
  echo z.B.:  %~nx0 mykurs26
  exit /b 1
)

set "PROJECT=%~1"
set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%.."
set "PROJECT_DIR=%ROOT_DIR%\courses\%PROJECT%"
set "CONFIG=%PROJECT_DIR%\config.env"
set "ROOT_ENV=%ROOT_DIR%\.env"

if not exist "%PROJECT_DIR%" (
  echo [ERROR] Projekt-Ordner nicht gefunden: "%PROJECT_DIR%"
  exit /b 1
)

if not exist "%CONFIG%" (
  echo [ERROR] config.env nicht gefunden: "%CONFIG%"
  exit /b 1
)

REM Load admin credentials from root .env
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

REM Load project config
for /f "usebackq delims=" %%L in ("%CONFIG%") do (
  set "LINE=%%L"
  if defined LINE (
    if not "!LINE!"=="" if not "!LINE:~0,1!"=="#" if /I not "!LINE:~0,2!"=="//" (
      for /f "tokens=1,* delims==" %%A in ("!LINE!") do set "%%A=%%B"
    )
  )
)

REM Remove quotes
for %%V in (DBHOST DBPORT DBNAME USER_PREFIX USER_COUNT USER_PAD) do (
  if defined %%V (
    set "_val=!%%V!"
    if "!_val:~0,1!"=="\"" if "!_val:~-1!"=="\"" set "%%V=!_val:~1,-1!"
  )
)

if not defined USER_PREFIX (
  echo [ERROR] USER_PREFIX fehlt in config.env
  exit /b 1
)
if not defined USER_COUNT set "USER_COUNT=30"
if not defined USER_PAD set "USER_PAD=2"

set "CSV_OUTPUT=%PROJECT_DIR%\user_credentials.csv"
set "TEMP_TABLE=public.temp_password_reset_%PROJECT%"

echo [INFO] Projekt       : %PROJECT%
echo [INFO] Admin User    : %ADMIN_USER%
echo [INFO] User Prefix   : %USER_PREFIX%
echo [INFO] User Count    : %USER_COUNT%
echo [INFO] DB            : %DBHOST%:%DBPORT%/%DBNAME%
echo [INFO] CSV Output    : %CSV_OUTPUT%
echo.
echo [WARN] ACHTUNG: Passwörter für ALLE User werden zurückgesetzt!
echo [WARN] Bestehende Sessions werden ungültig!
echo.
set /p CONFIRM="Fortfahren? (j/n): "
if /I not "%CONFIRM%"=="j" (
  echo Abgebrochen.
  exit /b 0
)

echo.
echo [INFO] Setze Passwörter zurück...

REM Temp-Tabelle erstellen
psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -c "DROP TABLE IF EXISTS %TEMP_TABLE%; CREATE TABLE %TEMP_TABLE% (username text, password text);" > nul 2>&1

REM SQL generieren und ausführen
set "SQLFILE=%TEMP%\reset_passwords_%PROJECT%.sql"
(
  echo BEGIN;
  echo DO $$
  echo DECLARE
  echo   user_prefix_v text := '%USER_PREFIX%';
  echo   user_count_v int := %USER_COUNT%;
  echo   user_pad_v int := %USER_PAD%;
  echo   mask text := 'FM' ^|^| repeat^('0', user_pad_v^);
  echo   i int;
  echo   uname text;
  echo   pwd text;
  echo BEGIN
  echo   FOR i IN 1..user_count_v LOOP
  echo     uname := user_prefix_v ^|^| to_char^(i, mask^);
  echo     pwd := substr^(md5^(random^(^)::text^), 1, 12^);
  echo.
  echo     IF EXISTS ^(SELECT 1 FROM pg_roles WHERE rolname = uname^) THEN
  echo       EXECUTE format^('ALTER ROLE %%I WITH PASSWORD %%L', uname, pwd^);
  echo       RAISE NOTICE 'Reset password for user %% to %%', uname, pwd;
  echo       INSERT INTO %TEMP_TABLE% ^(username, password^) VALUES ^(uname, pwd^);
  echo     ELSE
  echo       RAISE NOTICE 'User %% does not exist ^(skipped^)', uname;
  echo     END IF;
  echo   END LOOP;
  echo END
  echo $$;
  echo COMMIT;
) > "%SQLFILE%"

psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -f "%SQLFILE%"

if errorlevel 1 (
  echo [ERROR] Fehler beim Zurücksetzen der Passwörter
  del "%SQLFILE%" 2>nul
  exit /b 1
)

del "%SQLFILE%" 2>nul

REM CSV exportieren
echo [INFO] Exportiere neue Credentials nach CSV...
(
  echo username,password
  psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -t -A -F"," -c "SELECT username, password FROM %TEMP_TABLE% ORDER BY username"
) > "%CSV_OUTPUT%"

if errorlevel 1 (
  echo [ERROR] CSV-Export fehlgeschlagen
  exit /b 1
)

REM Temp-Tabelle löschen
psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -c "DROP TABLE IF EXISTS %TEMP_TABLE%;" > nul 2>&1

echo.
echo [SUCCESS] Passwörter zurückgesetzt!
echo [SUCCESS] Neue Credentials in: %CSV_OUTPUT%
echo.
echo Naechster Schritt: Env-Files neu generieren mit:
echo   python scripts\generate_env_files.py --project %PROJECT%
echo.
exit /b 0

