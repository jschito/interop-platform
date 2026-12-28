@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM =====================================================================
REM  setup_database.bat
REM  Erstellt PostGIS Extensions und setzt ili2pg Berechtigungen
REM  MUSS EINMALIG als Admin VOR dem ersten Import ausgeführt werden
REM  Usage: setup_database.bat <project>
REM  Example: setup_database.bat mykurs26
REM =====================================================================

if "%~1"=="" (
  echo Usage: %~nx0 ^<project^>
  echo z.B.:  %~nx0 mykurs26
  echo.
  echo ACHTUNG: Dieses Skript muss als DB-Admin ausgefuehrt werden!
  exit /b 1
)

set "PROJECT=%~1"
set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%.."
set "PROJECT_DIR=%ROOT_DIR%\courses\%PROJECT%"
set "CONFIG=%PROJECT_DIR%\config.env"
set "SQLFILE=%SCRIPT_DIR%setup_database.sql"
set "ROOT_ENV=%ROOT_DIR%\.env"

if not exist "%PROJECT_DIR%" (
  echo [ERROR] Projekt-Ordner nicht gefunden: "%PROJECT_DIR%"
  exit /b 1
)

if not exist "%CONFIG%" (
  echo [ERROR] config.env nicht gefunden: "%CONFIG%"
  exit /b 1
)

if not exist "%SQLFILE%" (
  echo [ERROR] SQL-Datei nicht gefunden: "%SQLFILE%"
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
for %%V in (DBHOST DBPORT DBNAME COURSE_NAME) do (
  if defined %%V (
    set "_val=!%%V!"
    if "!_val:~0,1!"=="\"" if "!_val:~-1!"=="\"" set "%%V=!_val:~1,-1!"
  )
)

if not defined COURSE_NAME set "COURSE_NAME=%PROJECT%"

echo =====================================================================
echo Database Setup fuer ili2pg
echo =====================================================================
echo [INFO] Projekt       : %PROJECT%
echo [INFO] Admin User    : %ADMIN_USER%
echo [INFO] Group Role    : %COURSE_NAME%
echo [INFO] DB            : %DBHOST%:%DBPORT%/%DBNAME%
echo.
echo [WARN] ACHTUNG: Dieses Skript erstellt PostGIS Extensions!
echo [WARN] Es benoetigt Superuser- oder CREATE EXTENSION-Rechte!
echo.
set /p CONFIRM="Fortfahren? (j/n): "
if /I not "%CONFIRM%"=="j" (
  echo Abgebrochen.
  exit /b 0
)

echo.
echo [INFO] Erstelle Extensions und setze Berechtigungen...

psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -v course_group_role=%COURSE_NAME% -f "%SQLFILE%"

if errorlevel 1 (
  echo [ERROR] Fehler beim Setup
  exit /b 1
)

echo.
echo [SUCCESS] Database Setup abgeschlossen!
echo [INFO] PostGIS und uuid-ossp Extensions erstellt
echo [INFO] Berechtigungen fuer %COURSE_NAME% gesetzt
echo.
echo Naechster Schritt: Daten importieren mit:
echo   scripts\import_data_to_schema.bat %PROJECT% 01 kgs
echo.
exit /b 0

