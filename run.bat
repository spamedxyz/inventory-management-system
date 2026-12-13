@echo off
setlocal
cd /d "%~dp0" || goto failed
if not exist ".venv\Scripts\activate.bat" (
    echo Run setup.bat first.
    goto failed
)
call ".venv\Scripts\activate.bat" || goto failed
python main.py %* || goto failed
exit /b 0
:failed
echo Inventory could not start. Check the messages above and inventory.log.
pause
exit /b 1
