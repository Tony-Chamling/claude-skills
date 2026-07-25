@echo off
echo Starting the web3d-studio 3D demo...
echo   Opening http://127.0.0.1:8096/demo.html
echo.
cd /d "%~dp0assets"
start "web3d-studio demo server" py -m http.server 8096
timeout /t 1 /nobreak >nul
start "" http://127.0.0.1:8096/demo.html
echo A separate black window is now running the local server.
echo (3D needs a local server; this still works with no internet.)
echo Close that window when you're done to stop it.
