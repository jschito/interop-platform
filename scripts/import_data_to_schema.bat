@echo off
setlocal EnableExtensions

REM =====================================================================
REM  Generic GIS Import Script (KGS, ISOS, etc.)
REM  Usage: import_data_to_schema.bat <project> <usernum> <schema_type>
REM  Example: import_data_to_schema.bat iat25 01 kgs
REM =====================================================================

if "%~1"=="" (
  echo Usage: %~nx0 ^<project^> ^<usernummer^> ^<schema_type^>
  echo z.B.:  %~nx0 mykurs 01 kgs
  exit /b 1
)
if "%~2"=="" (
  echo Usage: %~nx0 ^<project^> ^<usernummer^> ^<schema_type^>
  echo z.B.:  %~nx0 mykurs 01 kgs
  exit /b 1
)
if "%~3"=="" (
  echo Usage: %~nx0 ^<project^> ^<usernummer^> ^<schema_type^>
  echo z.B.:  %~nx0 mykurs 01 kgs
  exit /b 1
)

set "PROJECT=%~1"
set "USERNUM=%~2"
set "SCHEMA_TYPE=%~3"

REM KEIN automatisches Padding mehr - User gibt führende Nullen selbst ein
REM (z.B. 01, nicht 1)

set "SCRIPT_DIR=%~dp0"
set "ROOT_DIR=%SCRIPT_DIR%.."
set "PROJECT_DIR=%ROOT_DIR%\courses\%PROJECT%"
set "USERNAME=%PROJECT%_%USERNUM%"
set "ENVFILE=%PROJECT_DIR%\env_files\%USERNAME%.env"
set "CONFIG=%PROJECT_DIR%\config.env"

if not exist "%PROJECT_DIR%" (
  echo [ERROR] Projekt-Ordner nicht gefunden: "%PROJECT_DIR%"
  exit /b 1
)

if not exist "%CONFIG%" (
  echo [ERROR] Config-Datei nicht gefunden: "%CONFIG%"
  exit /b 1
)

if not exist "%ENVFILE%" (
  echo [ERROR] Env-Datei nicht gefunden: "%ENVFILE%"
  exit /b 1
)

REM Load config.env and user env
setlocal EnableDelayedExpansion
if exist "%CONFIG%" (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%CONFIG%") do (
    if not "%%~A"=="" set "%%~A=%%~B"
  )
)
for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%ENVFILE%") do (
  if not "%%~A"=="" set "%%~A=%%~B"
)
REM WICHTIG: KEIN endlocal hier, Variablen behalten!

REM Dynamically set schema variables (convert schema_type to uppercase)
call :UpperCase %SCHEMA_TYPE% SCHEMA_TYPE_UPPER
set "SCHEMA_VAR=%SCHEMA_TYPE_UPPER%_SCHEMA"
set "MODEL_VAR=%SCHEMA_TYPE_UPPER%_MODEL"
set "CATALOG_XML_VAR=%SCHEMA_TYPE_UPPER%_CATALOG_XML"
set "INVENTAR_XTF_VAR=%SCHEMA_TYPE_UPPER%_INVENTAR_XTF"
set "CATALOG_DATASET_VAR=%SCHEMA_TYPE_UPPER%_CATALOG_DATASET"
set "INVENTAR_DATASET_VAR=%SCHEMA_TYPE_UPPER%_INVENTAR_DATASET"

REM Get values from environment
for %%V in (DBUSR DBPWD JAVA ILI2PG_JAR DBHOST DBPORT DBNAME) do (
  if not defined %%V (
    echo [ERROR] %%V fehlt. Bitte in config.env oder %USERNAME%.env setzen.
    exit /b 1
  )
)
for %%V in (!SCHEMA_VAR! !MODEL_VAR! !CATALOG_XML_VAR! !INVENTAR_XTF_VAR! !CATALOG_DATASET_VAR! !INVENTAR_DATASET_VAR!) do (
  if not defined %%V (
    echo [ERROR] %%V fehlt. Bitte in config.env oder %USERNAME%.env setzen.
    exit /b 1
  )
)

REM Assign values to generic names for easier use
set "SCHEMA=!%SCHEMA_VAR%!"
set "MODEL=!%MODEL_VAR%!"
set "CATALOG_XML=!%CATALOG_XML_VAR%!"
set "INVENTAR_XTF=!%INVENTAR_XTF_VAR%!"
set "CATALOG_DATASET=!%CATALOG_DATASET_VAR%!"
set "INVENTAR_DATASET=!%INVENTAR_DATASET_VAR%!"

REM Convert relative paths to absolute paths (relative to project directory)
if not "%CATALOG_XML:~1,1%"==":" (
  set "CATALOG_XML=%PROJECT_DIR%\%CATALOG_XML%"
)
if not "%INVENTAR_XTF:~1,1%"==":" (
  set "INVENTAR_XTF=%PROJECT_DIR%\%INVENTAR_XTF%"
)

if not exist "%CATALOG_XML%" (
  echo [ERROR] CATALOG_XML existiert nicht: %CATALOG_XML%
  exit /b 1
)
if not exist "%INVENTAR_XTF%" (
  echo [ERROR] INVENTAR_XTF existiert nicht: %INVENTAR_XTF%
  exit /b 1
)

REM Info output
echo [INFO] Projekt   : %PROJECT%
echo [INFO] Benutzer  : %DBUSR%
echo [INFO] Schema    : %SCHEMA%
echo [INFO] Host/Port : %DBHOST%:%DBPORT%  DB: %DBNAME%
echo [INFO] Jar       : %ILI2PG_JAR%
echo [INFO] Model     : %MODEL%
echo [INFO] Catalog   : %CATALOG_XML%
echo [INFO] Inventar  : %INVENTAR_XTF%
echo.

REM Logging
set "LOGDIR=%PROJECT_DIR%\logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
for /f "tokens=1-4 delims=/:. " %%a in ("%date% %time%") do set "TS=%%d-%%b-%%c_%%a"
set "LOG1=%LOGDIR%\schemaimport_%USERNAME%_%SCHEMA_TYPE%_%TS%.log"
set "LOG2=%LOGDIR%\import_catalog_%USERNAME%_%SCHEMA_TYPE%_%TS%.log"
set "LOG3=%LOGDIR%\import_inventar_%USERNAME%_%SCHEMA_TYPE%_%TS%.log"

REM 1) Schema anlegen
echo ===================== Schema erstellen =====================
echo "%JAVA%" -jar "%ILI2PG_JAR%" --schemaimport --dbhost %DBHOST% --dbport %DBPORT% --dbusr %DBUSR% --dbpwd ******** --dbdatabase %DBNAME% --dbschema %SCHEMA% --models %MODEL% --defaultSrsAuth EPSG --defaultSrsCode 2056
echo -------------------------------------------------
echo Wird ausgefuehrt... (siehe %LOG1%)
"%JAVA%" -jar "%ILI2PG_JAR%" --schemaimport --dbhost %DBHOST% --dbport %DBPORT% --dbusr %DBUSR% --dbpwd %DBPWD% --dbdatabase %DBNAME% --dbschema %SCHEMA% ^
  --coalesceCatalogueRef --createNumChecks --createUnique --createFk --createFkIdx ^
  --coalesceMultiSurface --coalesceMultiLine --coalesceMultiPoint --coalesceArray ^
  --beautifyEnumDispName --createGeomIdx --createMetaInfo --expandMultilingual ^
  --createTypeConstraint --createEnumTabsWithId --createTidCol --smart2Inheritance ^
  --strokeArcs --createBasketCol=true --defaultSrsAuth EPSG --defaultSrsCode 2056 ^
  --preScript NULL --postScript NULL --createNlsTab --models %MODEL% --iliMetaAttrs NULL > "%LOG1%" 2>&1

if errorlevel 1 (
  echo [ERROR] Schema-Import fehlgeschlagen. Siehe %LOG1%
  type "%LOG1%"
  exit /b 1
)
echo [OK] Schema-Import erfolgreich
echo.

REM 2) Katalog importieren
echo ===================== Katalogdaten importieren =====================
echo "%JAVA%" -jar "%ILI2PG_JAR%" --import --importTid --dbhost %DBHOST% --dbport %DBPORT% --dbusr %DBUSR% --dbpwd ******** --dbdatabase %DBNAME% --dbschema %SCHEMA% --dataset %CATALOG_DATASET% "%CATALOG_XML%"
echo -------------------------------------------------
echo Wird ausgefuehrt... (siehe %LOG2%)
"%JAVA%" -jar "%ILI2PG_JAR%" --import --importTid --dbhost %DBHOST% --dbport %DBPORT% --dbusr %DBUSR% --dbpwd %DBPWD% --dbdatabase %DBNAME% --dbschema %SCHEMA% ^
  --dataset %CATALOG_DATASET% ^
  --iliMetaAttrs NULL ^
  "%CATALOG_XML%" > "%LOG2%" 2>&1

if errorlevel 1 (
  echo [ERROR] Katalog-Import fehlgeschlagen. Siehe %LOG2%
  type "%LOG2%"
  exit /b 1
)
echo [OK] Katalog-Import erfolgreich
echo.

REM 3) Inventar importieren
echo ===================== Inventardaten importieren =====================
echo "%JAVA%" -jar "%ILI2PG_JAR%" --import --importTid --dbhost %DBHOST% --dbport %DBPORT% --dbusr %DBUSR% --dbpwd ******** --dbdatabase %DBNAME% --dbschema %SCHEMA% --dataset %INVENTAR_DATASET% "%INVENTAR_XTF%"
echo -------------------------------------------------
echo Wird ausgefuehrt... (siehe %LOG3%)
"%JAVA%" -jar "%ILI2PG_JAR%" --import --importTid --dbhost %DBHOST% --dbport %DBPORT% --dbusr %DBUSR% --dbpwd %DBPWD% --dbdatabase %DBNAME% --dbschema %SCHEMA% ^
  --dataset %INVENTAR_DATASET% ^
  --iliMetaAttrs NULL ^
  "%INVENTAR_XTF%" > "%LOG3%" 2>&1

if errorlevel 1 (
  echo [ERROR] Inventar-Import fehlgeschlagen. Siehe %LOG3%
  type "%LOG3%"
  exit /b 1
)
echo [OK] Inventar-Import erfolgreich
echo.

echo [SUCCESS] Import abgeschlossen fuer %DBUSR% (Schema %SCHEMA_TYPE%: %SCHEMA%)
echo Logs:
echo   %LOG1%
echo   %LOG2%
echo   %LOG3%
pause
goto :eof

:UpperCase
REM Convert string to uppercase
set "_input=%~1"
set "_input=%_input:a=A%"
set "_input=%_input:b=B%"
set "_input=%_input:c=C%"
set "_input=%_input:d=D%"
set "_input=%_input:e=E%"
set "_input=%_input:f=F%"
set "_input=%_input:g=G%"
set "_input=%_input:h=H%"
set "_input=%_input:i=I%"
set "_input=%_input:j=J%"
set "_input=%_input:k=K%"
set "_input=%_input:l=L%"
set "_input=%_input:m=M%"
set "_input=%_input:n=N%"
set "_input=%_input:o=O%"
set "_input=%_input:p=P%"
set "_input=%_input:q=Q%"
set "_input=%_input:r=R%"
set "_input=%_input:s=S%"
set "_input=%_input:t=T%"
set "_input=%_input:u=U%"
set "_input=%_input:v=V%"
set "_input=%_input:w=W%"
set "_input=%_input:x=X%"
set "_input=%_input:y=Y%"
set "_input=%_input:z=Z%"
set "%~2=%_input%"
goto :eof

endlocal

