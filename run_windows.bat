@echo off
chcp 65001 >nul
cd /d "%~dp0"

if exist "dist\ExamApp.exe" (
    start "" "dist\ExamApp.exe" %*
    exit /b 0
)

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
if not defined PY set "PY=py -3.11"

if not exist ".venv" %PY% -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python dealquestionBank_gui06.py %*
pause
