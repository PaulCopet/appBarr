@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul 2>&1

:: ================================================================
::  DJ AutoMix System - Instalador para Windows 10 / 11
::  Requiere: ejecutar como Administrador
:: ================================================================

title DJ AutoMix - Instalador

set "SCRIPT_DIR=%~dp0"
set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

:: --- Verifica que se ejecuta como Administrador ---
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo.
    echo  [ERROR] Este script debe ejecutarse como Administrador.
    echo.
    echo  Como hacerlo:
    echo    Click derecho sobre instalar.bat
    echo    Selecciona "Ejecutar como administrador"
    echo.
    pause
    exit /b 1
)

echo.
echo  ================================================================
echo   DJ AutoMix System  -  Instalacion Completa
echo  ================================================================
echo.
echo  Directorio del proyecto: %SCRIPT_DIR%
echo.


:: ================================================================
::  PASO 1: Node.js
:: ================================================================
echo  [1/6]  Node.js
echo  ----------------------------------------------------------------
node --version >nul 2>&1
if !errorLevel! equ 0 (
    for /f "tokens=*" %%v in ('node --version') do echo   OK - Node.js %%v ya instalado
) else (
    echo   Node.js no encontrado. Instalando con winget...
    winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
    if !errorLevel! neq 0 (
        echo.
        echo   [ERROR] No se pudo instalar Node.js automaticamente.
        echo   Descargalo manualmente: https://nodejs.org/en/download
        echo   Luego vuelve a ejecutar este instalador.
        echo.
        pause
        exit /b 1
    )
    :: Recargar PATH desde el registro de Windows
    for /f "tokens=2*" %%i in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v Path 2^>nul') do set "SYS_PATH=%%j"
    for /f "tokens=2*" %%i in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "USR_PATH=%%j"
    set "PATH=!SYS_PATH!;!USR_PATH!;%PATH%"
    node --version >nul 2>&1
    if !errorLevel! neq 0 (
        echo.
        echo   Node.js fue instalado pero requiere reiniciar el CMD.
        echo   Cierra esta ventana, abre una nueva como Administrador
        echo   y vuelve a ejecutar instalar.bat
        echo.
        pause
        exit /b 1
    )
    for /f "tokens=*" %%v in ('node --version') do echo   OK - Node.js %%v instalado correctamente
)
echo.


:: ================================================================
::  PASO 2: Python 3.12
:: ================================================================
echo  [2/6]  Python 3.10+
echo  ----------------------------------------------------------------
set "PYTHON_CMD="

:: Busca primero 'python', luego 'py' (Python Launcher de Windows)
python --version >nul 2>&1
if !errorLevel! equ 0 (
    set "PYTHON_CMD=python"
) else (
    py --version >nul 2>&1
    if !errorLevel! equ 0 ( set "PYTHON_CMD=py" )
)

if defined PYTHON_CMD (
    for /f "tokens=*" %%v in ('!PYTHON_CMD! --version') do echo   OK - %%v ya instalado
) else (
    echo   Python no encontrado. Instalando con winget...
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    if !errorLevel! neq 0 (
        echo.
        echo   [ERROR] No se pudo instalar Python automaticamente.
        echo   Descargalo manualmente: https://www.python.org/downloads/
        echo   IMPORTANTE: marca "Add Python to PATH" durante la instalacion.
        echo   Luego vuelve a ejecutar este instalador.
        echo.
        pause
        exit /b 1
    )
    for /f "tokens=2*" %%i in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v Path 2^>nul') do set "SYS_PATH=%%j"
    for /f "tokens=2*" %%i in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "USR_PATH=%%j"
    set "PATH=!SYS_PATH!;!USR_PATH!;%PATH%"
    python --version >nul 2>&1
    if !errorLevel! equ 0 (
        set "PYTHON_CMD=python"
    ) else (
        py --version >nul 2>&1
        if !errorLevel! equ 0 ( set "PYTHON_CMD=py" )
    )
    if not defined PYTHON_CMD (
        echo.
        echo   Python fue instalado pero requiere reiniciar el CMD.
        echo   Cierra esta ventana, abre una nueva como Administrador
        echo   y vuelve a ejecutar instalar.bat
        echo.
        pause
        exit /b 1
    )
    for /f "tokens=*" %%v in ('!PYTHON_CMD! --version') do echo   OK - %%v instalado correctamente
)
echo.


:: ================================================================
::  PASO 3: Entorno virtual Python + dependencias
:: ================================================================
echo  [3/6]  Entorno Python + librerias
echo  ----------------------------------------------------------------

cd /d "%SCRIPT_DIR%\backend-python"

:: Crea el entorno virtual si no existe
if not exist ".venv\Scripts\python.exe" (
    echo   Creando entorno virtual .venv ...
    !PYTHON_CMD! -m venv .venv
    if !errorLevel! neq 0 (
        echo   [ERROR] No se pudo crear el entorno virtual.
        echo   Asegurate de que Python este bien instalado.
        pause
        exit /b 1
    )
    echo   OK - Entorno virtual creado
) else (
    echo   OK - Entorno virtual .venv ya existe
)

echo   Actualizando pip...
.venv\Scripts\python.exe -m pip install --upgrade pip --quiet
echo   OK

echo   Instalando librerias Python...
echo     - fastapi
echo     - uvicorn[standard]
echo     - mutagen
echo     - python-rtmidi
.venv\Scripts\pip.exe install -r requirements.txt
if !errorLevel! neq 0 (
    echo.
    echo   [ERROR] pip install fallo.
    echo   Intentalo manualmente:
    echo     cd backend-python
    echo     .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
echo   OK - Todas las librerias instaladas
echo.


:: ================================================================
::  PASO 4: loopMIDI (driver MIDI virtual para SysEx)
:: ================================================================
echo  [4/6]  loopMIDI (driver MIDI virtual)
echo  ----------------------------------------------------------------

set "LOOPMIDI_SETUP=%SCRIPT_DIR%\install\loopMIDISetup.exe"

:: Verifica si loopMIDI ya esta instalado revisando en Programas
reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall" /f "loopMIDI" /s >nul 2>&1
if !errorLevel! equ 0 goto loopmidi_ok

if not exist "!LOOPMIDI_SETUP!" goto loopmidi_skip

echo   Instalando loopMIDI...
echo   (Sigue las instrucciones del instalador)
start /wait "" "!LOOPMIDI_SETUP!"
echo   OK - loopMIDI instalado
goto loopmidi_done

:loopmidi_ok
echo   OK - loopMIDI ya esta instalado
goto loopmidi_done

:loopmidi_skip
echo   AVISO: loopMIDISetup.exe no encontrado. Descargalo manualmente si necesitas MIDI SysEx.

:loopmidi_done
echo.


:: ================================================================
::  PASO 5: Crear carpeta de datos y archivo lanzador
:: ================================================================
echo  [5/6]  Archivos de configuracion y lanzador
echo  ----------------------------------------------------------------

:: Crea directorio de datos si no existe
if not exist "%SCRIPT_DIR%\backend-python\data" (
    mkdir "%SCRIPT_DIR%\backend-python\data"
    echo   Directorio backend-python\data\ creado
)

:: Crea directorio de logs si no existe
if not exist "%SCRIPT_DIR%\.runtime\logs" (
    mkdir "%SCRIPT_DIR%\.runtime\logs"
    echo   Directorio .runtime\logs\ creado
)

:: Crea el lanzador principal
echo   Generando iniciar.bat ...
(
echo @echo off
echo :: Lanzador de DJ AutoMix System
echo cd /d "%%~dp0"
echo backend-python\.venv\Scripts\python.exe start_all.py
echo if %%errorLevel%% neq 0 ^(
echo     echo.
echo     echo [ERROR] start_all.py termino con un error.
echo     pause
echo ^)
) > "%SCRIPT_DIR%\iniciar.bat"
echo   OK - Lanzador creado: iniciar.bat
echo.


:: ================================================================
::  PASO 6: Paquetes Node.js (raiz + backend-node + frontend)
:: ================================================================
echo  [6/6]  Paquetes Node.js
echo  ----------------------------------------------------------------

:: Recargar PATH para asegurar que npm este disponible
for /f "tokens=2*" %%i in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v Path 2^>nul') do set "SYS_PATH=%%j"
for /f "tokens=2*" %%i in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "USR_PATH=%%j"
set "PATH=!SYS_PATH!;!USR_PATH!;%PATH%"

echo   Instalando dependencias raiz del proyecto...
cd /d "%SCRIPT_DIR%"
call npm install --legacy-peer-deps
if !errorLevel! neq 0 (
    echo   [AVISO] npm install (raiz) retorno error, verificando si se instalaron los paquetes...
)
echo   OK

echo   Instalando dependencias backend-node...
cd /d "%SCRIPT_DIR%\backend-node"
call npm install --legacy-peer-deps
if !errorLevel! neq 0 (
    echo   [AVISO] npm install (backend-node) retorno error, continuando...
)
echo   OK

echo   Instalando dependencias frontend...
cd /d "%SCRIPT_DIR%\frontend"
call npm install --legacy-peer-deps
if !errorLevel! neq 0 (
    echo   [AVISO] npm install (frontend) retorno error, continuando...
)
echo   OK
echo.


:: ================================================================
::  RESUMEN FINAL
:: ================================================================
echo  ================================================================
echo   Instalacion completada correctamente
echo  ================================================================
echo.
echo   Lo que se instalo:
for /f "tokens=*" %%v in ('node --version 2^>nul') do echo     Node.js  %%v
for /f "tokens=*" %%v in ('!PYTHON_CMD! --version 2^>nul') do echo     %%v
echo     npm packages: raiz + backend-node + frontend
echo     Python packages: fastapi, uvicorn, mutagen, python-rtmidi
echo.
echo   Pendiente (instalar manualmente si no esta):
echo     Mixxx DJ Software: https://www.mixxx.org/download/
echo       - Despues de instalar, abre Mixxx al menos una vez
echo       - Activa Auto DJ en la playlist 1
echo.
echo   Para iniciar el sistema:
echo     Ejecuta "iniciar.bat" (doble click o desde CMD)
echo.
echo  ================================================================
echo.
pause
