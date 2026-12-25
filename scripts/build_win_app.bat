@echo off
setlocal
cd /d "%~dp0\.."

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found. Running scripts\setup_win.bat first...
    call scripts\setup_win.bat
    if errorlevel 1 exit /b 1
)

call .venv\Scripts\activate.bat

python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller in .venv...
    pip install pyinstaller
    if errorlevel 1 exit /b 1
)

set "ICON_ARG="
if exist "QCue LX icon.ico" (
    set ICON_ARG=--icon "QCue LX icon.ico"
)

echo === Building ultra-lightweight single-file QCue LX.exe for Windows ===
pyinstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "QCue LX" ^
    %ICON_ARG% ^
    --add-data "fixtures;fixtures" ^
    --add-data "core/osc_profiles.json;core" ^
    --add-data "QCue LX icon.ico;." ^
    --hidden-import ui.main_window ^
    --hidden-import ui.theme ^
    --hidden-import pythonosc ^
    --hidden-import mido ^
    --hidden-import pygame ^
    --hidden-import core.joystick_engine ^
    --hidden-import core.joystick_profiles ^
    --exclude-module PySide6.QtMultimedia ^
    --exclude-module PySide6.QtMultimediaWidgets ^
    --exclude-module PySide6.QtOpenGL ^
    --exclude-module PySide6.QtOpenGLWidgets ^
    --exclude-module PySide6.QtWebEngineCore ^
    --exclude-module PySide6.QtWebEngineWidgets ^
    --exclude-module PySide6.QtPdf ^
    --exclude-module PySide6.QtPdfWidgets ^
    --exclude-module numpy ^
    --exclude-module OpenGL ^
    --exclude-module sounddevice ^
    main.py

if errorlevel 1 (
    echo Build failed.
    pause
    exit /b 1
)

echo === Built dist\QCue LX.exe ===
endlocal
