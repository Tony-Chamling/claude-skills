@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   Xtract - Vendor Invoice Extractor
echo ============================================
echo.

REM Find a real Python (prefer the 'py' launcher; avoids the Store stub).
set "PYEXE="
where py >nul 2>nul && set "PYEXE=py"
if not defined PYEXE ( if exist "C:\Python314\python.exe" set "PYEXE=C:\Python314\python.exe" )
if not defined PYEXE ( where python >nul 2>nul && set "PYEXE=python" )
if not defined PYEXE (
    echo ERROR: Python was not found.
    echo Install it from https://python.org and tick "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

echo Using Python: %PYEXE%
echo Reading everything in 'inbox' (PDFs and photos)...
echo.
%PYEXE% "%~dp0extract_invoices.py"
if errorlevel 1 (
    echo.
    echo There was a problem - see the message above.
)
echo.
echo ============================================
echo Done. Open Vendor_Invoices.xlsx to see results.
echo ============================================
pause
