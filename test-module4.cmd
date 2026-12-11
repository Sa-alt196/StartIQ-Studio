@echo off
setlocal
cd /d "%~dp0"
pushd backend
.venv\Scripts\python.exe manage.py test accounts startups
if errorlevel 1 (popd & goto fail)
.venv\Scripts\python.exe -m unittest module4_services.test_services
if errorlevel 1 (popd & goto fail)
popd
call npm.cmd --prefix frontend run build
if errorlevel 1 goto fail
echo All automated checks passed. Browser smoke tests still required.
pause
exit /b 0
:fail
echo A test or build failed. Review the output above.
pause
exit /b 1
