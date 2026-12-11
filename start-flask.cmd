@echo off
cd /d "%~dp0backend"
.venv\Scripts\python.exe -m flask --app module4_services.flask_service:app run --host 127.0.0.1 --port 8002
pause
