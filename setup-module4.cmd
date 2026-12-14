@echo off
setlocal
cd /d "%~dp0"
if not exist backend\.venv\Scripts\python.exe goto fail
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto fail
backend\.venv\Scripts\python.exe backend\manage.py check
if errorlevel 1 goto fail
echo Module 4 dependencies ready. No database reset or seeding performed.
pause
exit /b 0
:fail
echo Setup failed. Check the error above. Existing database was not reset.
pause
exit /b 1
