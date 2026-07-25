@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   Xtract - one-time setup
echo ============================================
echo Installing the required libraries into the 'libs' folder.
echo This needs internet and may take a few minutes...
echo.

set "BOOT="
where py >nul 2>nul && set "BOOT=py"
if not defined BOOT ( if exist "C:\Python314\python.exe" set "BOOT=C:\Python314\python.exe" )
if not defined BOOT ( where python >nul 2>nul && set "BOOT=python" )
if not defined BOOT (
    echo ERROR: Python was not found.
    echo Install it from https://python.org and tick "Add Python to PATH", then run setup again.
    pause & exit /b 1
)

echo [1/2] Core extractor (PDF text + Excel)...
%BOOT% -m pip install --target "%~dp0libs" --no-warn-script-location pdfplumber openpyxl pypdfium2

echo.
echo [2/2] Photo support: offline OCR + searchable-PDF + optional AI reader...
%BOOT% -m pip install --target "%~dp0libs" --no-warn-script-location rapidocr-onnxruntime reportlab numpy anthropic

echo.
echo ============================================
echo Setup complete. You can now use run.bat.
echo (Drop PDFs or photos into the single 'inbox' folder.)
echo ============================================
pause
