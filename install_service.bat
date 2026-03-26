@echo off
setlocal EnableDelayedExpansion

echo ============================================
echo  Instalador del Telegram Music Bot
echo ============================================
echo.

:: Verificar que se ejecuta como administrador
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Ejecuta este script como Administrador.
    echo Clic derecho en el archivo ^> "Ejecutar como administrador"
    pause
    exit /b 1
)

:: Detectar Python
for /f "delims=" %%i in ('where python 2^>nul') do set PYTHON_PATH=%%i
if not defined PYTHON_PATH (
    echo ERROR: Python no encontrado. Instalalo desde https://python.org
    echo Asegurate de marcar "Add Python to PATH" durante la instalacion.
    pause
    exit /b 1
)
echo [OK] Python encontrado: %PYTHON_PATH%

:: Verificar ffmpeg
where ffmpeg >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: ffmpeg no encontrado.
    echo Descargalo desde https://ffmpeg.org/download.html
    echo Extrae el zip y agrega la carpeta bin\ al PATH de Windows.
    pause
    exit /b 1
)
echo [OK] ffmpeg encontrado.

:: Verificar NSSM
where nssm >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: nssm no encontrado.
    echo Descargalo desde https://nssm.cc/download
    echo Copia nssm.exe ^(carpeta win64^) a C:\Windows\System32\
    pause
    exit /b 1
)
echo [OK] nssm encontrado.

:: Verificar .env
if not exist "%~dp0.env" (
    echo ERROR: Archivo .env no encontrado.
    echo Crea el archivo .env con: BOT_TOKEN=tu_token_aqui
    pause
    exit /b 1
)
echo [OK] Archivo .env encontrado.

:: Instalar dependencias
echo.
echo Instalando dependencias de Python...
"%PYTHON_PATH%" -m pip install -r "%~dp0requirements.txt" --quiet
if %errorlevel% neq 0 (
    echo ERROR: Fallo la instalacion de dependencias.
    pause
    exit /b 1
)
echo [OK] Dependencias instaladas.

:: Eliminar servicio anterior si existe
nssm status TelegramMusicBot >nul 2>&1
if %errorlevel% equ 0 (
    echo.
    echo Eliminando servicio anterior...
    nssm stop TelegramMusicBot >nul 2>&1
    nssm remove TelegramMusicBot confirm >nul 2>&1
    echo [OK] Servicio anterior eliminado.
)

:: Instalar el servicio
echo.
echo Instalando servicio de Windows...
nssm install TelegramMusicBot "%PYTHON_PATH%" bot.py
nssm set TelegramMusicBot AppDirectory "%~dp0"
nssm set TelegramMusicBot DisplayName "Telegram Music Bot"
nssm set TelegramMusicBot Description "Bot de Telegram para descargar musica desde SoundCloud"
nssm set TelegramMusicBot Start SERVICE_AUTO_START
nssm set TelegramMusicBot AppStdout "%~dp0bot.log"
nssm set TelegramMusicBot AppStderr "%~dp0bot.log"
nssm set TelegramMusicBot AppRotateFiles 1
nssm set TelegramMusicBot AppRotateBytes 5242880

:: Iniciar el servicio
echo.
echo Iniciando el servicio...
nssm start TelegramMusicBot
if %errorlevel% neq 0 (
    echo ERROR: No se pudo iniciar el servicio.
    echo Revisa bot.log para ver el error.
    pause
    exit /b 1
)

echo.
echo ============================================
echo  Bot instalado y corriendo correctamente.
echo  Se iniciara automaticamente con Windows.
echo.
echo  Para ver los logs: bot.log en esta carpeta
echo  Para detener:      nssm stop TelegramMusicBot
echo  Para desinstalar:  nssm remove TelegramMusicBot
echo ============================================
pause
