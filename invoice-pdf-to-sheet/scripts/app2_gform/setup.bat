@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   Xtract Form engine - one-time setup
echo ============================================
echo Installing libraries into the 'libs' folder (needs internet)...
echo.

set "BOOT="
where py >nul 2>nul && set "BOOT=py"
if not defined BOOT ( if exist "C:\Python314\python.exe" set "BOOT=C:\Python314\python.exe" )
if not defined BOOT ( where python >nul 2>nul && set "BOOT=python" )
if not defined BOOT (
    echo ERROR: Python was not found. Install from https://python.org (tick "Add to PATH").
    pause & exit /b 1
)

%BOOT% -m pip install --target "%~dp0libs" --no-warn-script-location pdfplumber openpyxl pypdfium2 rapidocr-onnxruntime reportlab numpy anthropic

echo.
echo ============================================
echo Setup complete. Now fill in config.txt, then use run.bat.
echo (See SETUP.txt for the Google Form / Sheet steps.)
echo ============================================
pause
