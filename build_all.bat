@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM ExamApp one-click build for Windows.
REM Builds Windows and assembles its zip; bundles all three platforms if available.
REM
REM Usage:
REM   build_all.bat
REM   set ARTIFACTS_DIR=<dir> && build_all.bat   (bundle from CI artifacts)
REM   set SKIP_BUILD=1 && build_all.bat          (skip build, package only)

set "DO_PAUSE=1"
if /i "%CI%"=="true" set "DO_PAUSE=0"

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
    if "%DO_PAUSE%"=="1" pause
    exit /b 1
)

echo [INFO] Using Python: %PY%

REM Collect CI artifacts (optional)
if defined ARTIFACTS_DIR (
    if not exist "%ARTIFACTS_DIR%" (
        echo ERROR: ARTIFACTS_DIR not found: %ARTIFACTS_DIR%
        if "%DO_PAUSE%"=="1" pause
        exit /b 1
    )
    echo [INFO] Collecting CI artifacts: %ARTIFACTS_DIR%
    %PY% make_release.py --collect "%ARTIFACTS_DIR%"
    if errorlevel 1 goto :fail
)

REM Build Windows
if not "%SKIP_BUILD%"=="1" (
    call build_windows.bat
    if errorlevel 1 goto :fail
) else (
    echo [INFO] Build skipped - SKIP_BUILD=1.
)

REM Assemble Windows release
echo [INFO] Assembling windows release...
%PY% make_release.py --platform windows
if errorlevel 1 goto :fail

REM Try to bundle all three platforms
echo [INFO] Bundling all platforms...
%PY% make_release.py --bundle
if errorlevel 1 (
    echo [WARN] Not all platform packages are available. Bundle skipped.
    echo [WARN] Build on other platforms, or use GitHub Actions to build all at once.
)

echo [INFO] Platform package: dist\ExamApp-windows-*.zip
echo [INFO] Done.
if "%DO_PAUSE%"=="1" pause
exit /b 0

:fail
echo ERROR: Build failed. See messages above.
if "%DO_PAUSE%"=="1" pause
exit /b 1
