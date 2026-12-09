@echo off
setlocal
cd /d "%~dp0"
echo Installing local StartIQ starter dependencies...
python -m venv backend\.venv
if errorlevel 1 goto fail
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto fail
backend\.venv\Scripts\python.exe backend\manage.py migrate
if errorlevel 1 goto fail
backend\.venv\Scripts\python.exe backend\manage.py seed_demo
if errorlevel 1 goto fail
cd frontend
call npm.cmd install
if errorlevel 1 goto fail
echo Setup complete. Run start-backend.cmd and start-frontend.cmd in separate terminals.
pause
exit /b 0
:fail
echo Setup failed. Read the error above.
pause
exit /b 1
