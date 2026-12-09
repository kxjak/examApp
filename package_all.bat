@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   ExamApp One-Click Package (Windows)
echo ============================================

set "DO_PAUSE=1"
if /i "%CI%"=="true" set "DO_PAUSE=0"

call build_windows.bat
if errorlevel 1 exit /b 1

set "PY="
for %%P in ("C:\Python311\python.exe" "C:\Python312\python.exe") do (
    if exist %%P set "PY=%%~P"
)
if not defined PY set "PY=python"

%PY% make_release.py --platform windows
if errorlevel 1 exit /b 1

echo.
echo Done. Package: dist\ExamApp-windows-*.zip
if "%DO_PAUSE%"=="1" pause
