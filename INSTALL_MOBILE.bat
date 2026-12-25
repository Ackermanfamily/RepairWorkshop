@echo off
setlocal
cd /d "%~dp0mobile"
where node >nul 2>nul
if errorlevel 1 (
    echo Install Node.js 24 LTS from https://nodejs.org/
    pause
    exit /b 1
)
node -e "const [a,b]=process.versions.node.split('.').map(Number);process.exit(a<22||(a===22&&b<13)?1:0)"
if errorlevel 1 (
    echo Node.js 22.13 or newer required. Use Node.js 24 LTS.
    pause
    exit /b 1
)
call npm ci
if errorlevel 1 (
    echo Installation failed. Check your internet connection.
    pause
    exit /b 1
)
echo Mobile dependencies installed. Run START_MOBILE.bat or START_MOBILE_WEB.bat.
pause
