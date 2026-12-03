
@echo off

setlocal

cd /d "%~dp0"

title MTD Application Builder

echo ============================================
echo MTD Lesson Report Generator - Build Utility
echo ============================================

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 goto failed
)

call ".venv\Scripts\activate.bat"

echo Installing build dependencies...

python -m pip install --upgrade pip
if errorlevel 1 goto failed

python -m pip install -e ".[dev,diarization]"
if errorlevel 1 goto failed

echo Compiling application...

python build.py %*
if errorlevel 1 goto failed

echo.
echo Build completed successfully.

explorer "%~dp0dist"

pause
exit /b 0

:failed

echo.
echo Build failed. Review the errors above.

pause
exit /b 1
