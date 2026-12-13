@echo off
setlocal
cd /d "%~dp0" || goto failed
if exist ".venv\Scripts\python.exe" goto verify
where py >nul 2>&1
if errorlevel 1 goto pythonpath
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 goto pythonpath
py -3 -m venv ".venv" || goto failed
goto verify
:pythonpath
where python >nul 2>&1 || goto nopython
python -c "import sys; sys.exit(sys.version_info < (3, 11))" || goto nopython
python -m venv ".venv" || goto failed
:verify
".venv\Scripts\python.exe" -c "import sys, tkinter; sys.exit(sys.version_info < (3, 11))" || goto nopython
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
".venv\Scripts\python.exe" main.py --init-only || goto failed
echo.
echo Setup complete. Double-click run.bat to start the application.
pause
exit /b 0
:nopython
echo Install Python 3.11 or newer with Tcl/Tk and IDLE, then rerun setup.bat.
goto failed
:failed
echo Setup failed. Review the error above. If the virtual environment is damaged,
echo delete only the .venv folder and retry. Setup requires internet access.
pause
exit /b 1
