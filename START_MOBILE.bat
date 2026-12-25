@echo off
setlocal
cd /d "%~dp0mobile"
if not exist "node_modules\.bin\expo.cmd" (
    echo Run INSTALL_MOBILE.bat first.
    pause
    exit /b 1
)
call npm start -- --go
if errorlevel 1 pause
