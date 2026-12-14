@echo off
setlocal
cd /d "%~dp0"
if not exist backend\.venv\Scripts\python.exe goto fail
backend\.venv\Scripts\python.exe -c "import rest_framework, drf_spectacular, fastapi, flask, uvicorn, httpx"
if errorlevel 1 goto fail
powershell -NoProfile -Command "if (Get-NetTCPConnection -State Listen -LocalPort 8000,8001,8002,5173 -ErrorAction SilentlyContinue) {exit 1}"
if errorlevel 1 (
 echo One or more project ports are in use. Stop the existing servers and retry.
 pause
 exit /b 1
)
start "StartIQ Django" cmd /k call start-backend.cmd
start "StartIQ FastAPI" cmd /k call start-fastapi.cmd
start "StartIQ Flask" cmd /k call start-flask.cmd
set STARTIQ_MODULE4=1
start "StartIQ React" cmd /k call start-frontend.cmd
powershell -NoProfile -Command "for ($i=0; $i -lt 45; $i++) { $ok=$true; foreach ($url in @('http://127.0.0.1:8000/api/health/','http://127.0.0.1:8001/health','http://127.0.0.1:8002/health','http://localhost:5173/')) {try {Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 2 | Out-Null} catch {$ok=$false}}; if ($ok) {exit 0}; Start-Sleep 1}; exit 1"
if errorlevel 1 goto fail
start "" "http://localhost:5173/"
exit /b 0
:fail
echo Module 4 could not start. Run setup-module4.cmd if needed and inspect the server windows.
pause
exit /b 1
