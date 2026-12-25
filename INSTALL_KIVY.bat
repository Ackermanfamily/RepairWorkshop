@echo off
setlocal
cd /d "%~dp0"
echo Finding standard 64-bit Python 3.14...
set "PYTHON_CMD="
py -3.14 -c "import sys,sysconfig,struct; sys.exit(not (sys.version_info[:2]==(3,14) and not sysconfig.get_config_var('Py_GIL_DISABLED') and struct.calcsize('P')==8))" >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=py -3.14"
if not defined PYTHON_CMD (
    python -c "import sys,sysconfig,struct; sys.exit(not (sys.version_info[:2]==(3,14) and not sysconfig.get_config_var('Py_GIL_DISABLED') and struct.calcsize('P')==8))" >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=python"
)
if not defined PYTHON_CMD (
    echo Standard 64-bit Python 3.14 was not found.
    echo Install Python 3.14 x64 from python.org, not the free-threaded build.
    echo Enable the Python launcher or add Python to PATH.
    echo Check with: py -3.14 --version
    echo Or: python --version
    pause
    exit /b 1
)
%PYTHON_CMD% --version
if exist ".venv314\Scripts\python.exe" (
    ".venv314\Scripts\python.exe" -c "import sys,sysconfig,struct; sys.exit(not (sys.version_info[:2]==(3,14) and not sysconfig.get_config_var('Py_GIL_DISABLED') and struct.calcsize('P')==8))"
    if errorlevel 1 (
        echo The existing .venv314 is invalid. Delete only .venv314 and retry.
        pause
        exit /b 1
    )
) else (
    %PYTHON_CMD% -m venv .venv314
    if errorlevel 1 (
        echo Could not create the virtual environment. Check Python installation.
        pause
        exit /b 1
    )
)
".venv314\Scripts\python.exe" -m pip install --only-binary=:all: -r desktop\requirements.txt
if errorlevel 1 (
    echo Installation failed. Check internet access and try again.
    pause
    exit /b 1
)
".venv314\Scripts\python.exe" -c "import sys,kivy; print(sys.version); print('Kivy:',kivy.__version__); assert kivy.__version__=='2.3.2'"
if errorlevel 1 (
    echo Kivy check failed. See the error above.
    pause
    exit /b 1
)
echo Installation complete.
echo Start START_DESKTOP.bat.
pause
