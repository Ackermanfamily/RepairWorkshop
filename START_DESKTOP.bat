@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv314\Scripts\python.exe" (
    echo Run INSTALL_KIVY.bat first.
    pause
    exit /b 1
)
".venv314\Scripts\python.exe" -c "import sys,sysconfig; sys.exit(not (sys.version_info[:2]==(3,14) and not sysconfig.get_config_var('Py_GIL_DISABLED')))"
if errorlevel 1 (
    echo Invalid Python version. Delete only .venv314 and run INSTALL_KIVY.bat again.
    pause
    exit /b 1
)
".venv314\Scripts\python.exe" -c "import importlib.metadata as m; assert m.version('Kivy')=='2.3.2'" >nul 2>nul
if errorlevel 1 (
    echo Kivy 2.3.2 is missing. Run INSTALL_KIVY.bat.
    pause
    exit /b 1
)
".venv314\Scripts\python.exe" desktop\kivy_desktop.py
if errorlevel 1 pause
