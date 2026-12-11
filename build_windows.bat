@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM Skip pause in CI / automation to avoid hanging.
set "DO_PAUSE=1"
if /i "%CI%"=="true" set "DO_PAUSE=0"
if /i "%SKIP_RELEASE%"=="1" set "DO_PAUSE=0"

REM A Python with tkinter is required to build the GUI.
set "PY="
for %%P in ("C:\Python311\python.exe" "C:\Python312\python.exe") do (
    if exist %%P (
        %%P -c "import tkinter" >nul 2>nul
        if not errorlevel 1 set "PY=%%~P"
    )
)
if not defined PY (
    python -c "import tkinter" >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    py -3.11 -c "import tkinter" >nul 2>nul
    if not errorlevel 1 set "PY=py -3.11"
)
if not defined PY (
    echo ERROR: No Python with tkinter found. Cannot build GUI.
    echo Please install Python 3.10+ with tcl/Tk support.
    if "%DO_PAUSE%"=="1" pause
    exit /b 1
)

echo Using Python: %PY%
echo Installing dependencies...
%PY% -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :fail

echo Building Windows one-file executable...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name ExamApp dealquestionBank_gui07.py
if errorlevel 1 goto :fail

if not exist "dist\ExamApp.exe" (
    echo ERROR: Build output missing: dist\ExamApp.exe
    goto :fail
)

echo.
echo Done: dist\ExamApp.exe
if "%DO_PAUSE%"=="1" pause
exit /b 0

:fail
echo ERROR: Build failed. See messages above.
if "%DO_PAUSE%"=="1" pause
exit /b 1
