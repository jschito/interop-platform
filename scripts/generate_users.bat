@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM =====================================================================
REM  generate_users.bat (generalized version)
REM  Creates course users + schemas using generate_users.sql
REM  Usage: generate_users.bat <project> [admin_user]
REM  Example: generate_users.bat iat25
REM  Loads credentials from root .env (USER/PASSWORD/DATABASE/HOST/PORT)
REM  Optional: set DRYRUN=1 before calling to only show command.
REM =====================================================================

if "%~1"=="" (
  echo Usage: %~nx0 ^<project^> [admin_user]
  echo z.B.:  %~nx0 iat25
  exit /b 1
)

set "PROJECT=%~1"
set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%.."
set "PROJECT_DIR=%ROOT_DIR%\courses\%PROJECT%"
set "CONFIG=%PROJECT_DIR%\config.env"
set "SQLFILE=%SCRIPT_DIR%generate_users.sql"
set "ROOT_ENV=%ROOT_DIR%\.env"

if not "%~2"=="" set "ADMIN_USER=%~2"

if not exist "%PROJECT_DIR%" (
  echo [ERROR] Projekt-Ordner nicht gefunden: "%PROJECT_DIR%"
  exit /b 1
)

if not exist "%CONFIG%" (
  echo [ERROR] config.env nicht gefunden: "%CONFIG%"
  exit /b 1
)

if not exist "%SQLFILE%" (
  echo [ERROR] generate_users.sql nicht gefunden: "%SQLFILE%"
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
  echo [ERROR] Admin user nicht gesetzt. Bitte in .env setzen oder als Argument uebergeben.
  exit /b 1
)

REM Load project-specific config.env
for /f "usebackq delims=" %%L in ("%CONFIG%") do (
  set "LINE=%%L"
  if defined LINE (
    if not "!LINE!"=="" if not "!LINE:~0,1!"=="#" if /I not "!LINE:~0,2!"=="//" (
      for /f "tokens=1,* delims==" %%A in ("!LINE!") do set "%%A=%%B"
    )
  )
)

REM Remove quotes if present
for %%V in (JAVA ILI2PG_JAR DBHOST DBPORT DBNAME ADMIN_USER PGPASSWORD COURSE_NAME USER_PREFIX USER_COUNT USER_PAD SCHEMA_SUFFIXES) do (
  if defined %%V (
    set "_val=!%%V!"
    if "!_val:~0,1!"=="\"" if "!_val:~-1!"=="\"" set "%%V=!_val:~1,-1!"
  )
)

REM Set defaults if not provided
if not defined COURSE_NAME set "COURSE_NAME=%PROJECT%"
if not defined USER_COUNT set "USER_COUNT=30"
if not defined USER_PAD set "USER_PAD=2"
if not defined SCHEMA_SUFFIXES set "SCHEMA_SUFFIXES=kgs,isos,result"

REM Verify required variables
for %%V in (DBHOST DBPORT DBNAME USER_PREFIX USER_COUNT USER_PAD SCHEMA_SUFFIXES) do (
  if not defined %%V (
    echo [ERROR] %%V fehlt in config.env
    exit /b 1
  )
)

REM CSV-Output-Pfad setzen (absolut für PostgreSQL \copy)
set "CSV_OUTPUT=%PROJECT_DIR%\user_credentials.csv"

echo [INFO] Projekt       : %PROJECT%
echo [INFO] Admin User    : %ADMIN_USER%
echo [INFO] Group Role    : %COURSE_NAME%
echo [INFO] Prefix        : %USER_PREFIX%
echo [INFO] Count / Pad   : %USER_COUNT% / %USER_PAD%
echo [INFO] Schemas       : %SCHEMA_SUFFIXES%
echo [INFO] DB            : %DBHOST%:%DBPORT%/%DBNAME%
echo [INFO] CSV Output    : %CSV_OUTPUT%
if defined PGPASSWORD (echo [INFO] Passwort bereit) else echo [WARN] Kein Passwort (PGPASSWORD) gesetzt.

echo [INFO] Fuehre psql aus ...
setlocal disableDelayedExpansion
if defined DRYRUN (
  echo psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -v course_group_role=%COURSE_NAME% -v user_prefix=%USER_PREFIX% -v user_count=%USER_COUNT% -v user_pad=%USER_PAD% -v schema_suffixes=%SCHEMA_SUFFIXES% -f "%SQLFILE%"
  echo [DRYRUN] Keine Ausfuehrung.
  endlocal & exit /b 0
) else (
  psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -v course_group_role=%COURSE_NAME% -v user_prefix=%USER_PREFIX% -v user_count=%USER_COUNT% -v user_pad=%USER_PAD% -v schema_suffixes=%SCHEMA_SUFFIXES% -f "%SQLFILE%"
)
endlocal

if errorlevel 1 echo [ERROR] psql Fehler %errorlevel% & exit /b %errorlevel%

REM Prüfe ob neue User erstellt wurden (Temp-Tabelle hat Einträge)
echo [INFO] Pruefe ob neue User erstellt wurden...
psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -t -A -c "SELECT COUNT(*) FROM public.temp_user_credentials_export" > "%TEMP%\user_count.txt" 2>nul
set /p NEW_USER_COUNT=<"%TEMP%\user_count.txt"
del "%TEMP%\user_count.txt" 2>nul

REM Leerzeichen entfernen
set "NEW_USER_COUNT=%NEW_USER_COUNT: =%"

if "%NEW_USER_COUNT%"=="0" (
  echo [WARN] Keine neuen User erstellt - alle User existieren bereits!
  if exist "%CSV_OUTPUT%" (
    echo [INFO] Bestehendes CSV wird beibehalten: %CSV_OUTPUT%
  ) else (
    echo [WARN] Kein CSV vorhanden - Passwörter für bestehende User können nicht abgerufen werden.
    echo [WARN] Hinweis: Passwörter sind in PostgreSQL gehasht gespeichert.
  )
) else (
  echo [INFO] %NEW_USER_COUNT% neue User erstellt - exportiere Credentials nach CSV...
  (
    echo username,password
    psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -t -A -F"," -c "SELECT username, password FROM public.temp_user_credentials_export ORDER BY username"
  ) > "%CSV_OUTPUT%"

  if errorlevel 1 (
    echo [WARN] CSV-Export fehlgeschlagen - bitte manuell exportieren
    echo [WARN] SQL: SELECT username, password FROM public.temp_user_credentials_export;
  ) else (
    echo [SUCCESS] Credentials exportiert nach: %CSV_OUTPUT%
  )
)

REM Temp-Tabelle aufräumen
psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -c "DROP TABLE IF EXISTS public.temp_user_credentials_export;" > nul 2>&1

echo.
echo [SUCCESS] User und Schemas erstellt!
echo.
echo Naechster Schritt: Env-Files generieren mit:
echo   python scripts\generate_env_files.py --project %PROJECT%
echo.
exit /b 0

