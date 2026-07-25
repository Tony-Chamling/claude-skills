@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   Xtract Form engine (App #2)
echo ============================================
echo.

set "PYEXE="
where py >nul 2>nul && set "PYEXE=py"
if not defined PYEXE ( if exist "C:\Python314\python.exe" set "PYEXE=C:\Python314\python.exe" )
if not defined PYEXE ( where python >nul 2>nul && set "PYEXE=python" )

if not defined PYEXE (
    echo ERROR: Python was not found.
    echo Install it from https://python.org and tick "Add Python to PATH".
    pause & exit /b 1
)

%PYEXE% "%~dp0process_forms.py"
if errorlevel 1 (
    echo.
    echo There was a problem - see the message above.
    pause
)
