@echo off
cd /d "%~dp0backend"
.venv\Scripts\python.exe -m uvicorn module4_services.fast_service:app --host 127.0.0.1 --port 8001
pause
