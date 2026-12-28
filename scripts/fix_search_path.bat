@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM =====================================================================
REM  fix_search_path.bat
REM  Setzt search_path für bestehende User (Bugfix für ili2pg Problem)
REM  Usage: fix_search_path.bat <project>
REM  Example: fix_search_path.bat mykurs26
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

if not exist "%CONFIG%" (
  echo [ERROR] config.env nicht gefunden: "%CONFIG%"
  exit /b 1
)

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
for %%V in (DBHOST DBPORT DBNAME USER_PREFIX USER_COUNT USER_PAD SCHEMA_SUFFIXES) do (
  if defined %%V (
    set "_val=!%%V!"
    if "!_val:~0,1!"=="\"" if "!_val:~-1!"=="\"" set "%%V=!_val:~1,-1!"
  )
)

if not defined USER_PREFIX set "USER_PREFIX=%PROJECT%_"
if not defined USER_COUNT set "USER_COUNT=30"
if not defined USER_PAD set "USER_PAD=2"
if not defined SCHEMA_SUFFIXES set "SCHEMA_SUFFIXES=kgs,isos,result"

echo [INFO] Projekt       : %PROJECT%
echo [INFO] Admin User    : %ADMIN_USER%
echo [INFO] User Prefix   : %USER_PREFIX%
echo [INFO] Schema Suffixes: %SCHEMA_SUFFIXES%
echo.
echo [INFO] Setze search_path für alle User...

REM Generiere SQL
set "SQLFILE=%TEMP%\fix_search_path_%PROJECT%.sql"
(
  echo DO $$
  echo DECLARE
  echo   user_prefix_v text := '%USER_PREFIX%';
  echo   user_count_v int := %USER_COUNT%;
  echo   user_pad_v int := %USER_PAD%;
  echo   suffixes text[] := string_to_array^('%SCHEMA_SUFFIXES%', ','  ^);
  echo   mask text := 'FM' ^|^| repeat^('0', user_pad_v^);
  echo   i int;
  echo   uname text;
  echo   sfx text;
  echo   sname text;
  echo   user_search_path text;
  echo BEGIN
  echo   FOR i IN 1..user_count_v LOOP
  echo     uname := user_prefix_v ^|^| to_char^(i, mask^);
  echo     user_search_path := '';
  echo.
  echo     FOREACH sfx IN ARRAY suffixes LOOP
  echo       sfx := trim^(sfx^);
  echo       sname := sfx ^|^| '_' ^|^| to_char^(i, mask^);
  echo       IF user_search_path = '' THEN
  echo         user_search_path := sname;
  echo       ELSE
  echo         user_search_path := user_search_path ^|^| ',' ^|^| sname;
  echo       END IF;
  echo     END LOOP;
  echo.
  echo     IF EXISTS ^(SELECT 1 FROM pg_roles WHERE rolname = uname^) THEN
  echo       EXECUTE format^('ALTER ROLE %%I SET search_path TO %%s,public', uname, user_search_path^);
  echo       RAISE NOTICE 'Set search_path for %% to: %%,public', uname, user_search_path;
  echo     END IF;
  echo   END LOOP;
  echo END
  echo $$;
) > "%SQLFILE%"

psql -h %DBHOST% -p %DBPORT% -d %DBNAME% -U %ADMIN_USER% -f "%SQLFILE%"

if errorlevel 1 (
  echo [ERROR] Fehler beim Setzen der search_paths
  del "%SQLFILE%" 2>nul
  exit /b 1
)

del "%SQLFILE%" 2>nul

echo.
echo [SUCCESS] search_path für alle User gesetzt!
echo [INFO] Jetzt sollte ili2pg funktionieren.
echo.
echo Naechster Schritt: Import erneut versuchen:
echo   scripts\import_data_to_schema.bat %PROJECT% 10 kgs
echo.
exit /b 0

