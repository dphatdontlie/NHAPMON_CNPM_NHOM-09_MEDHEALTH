@echo off
setlocal
pushd "%~dp0"

if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>&1
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3 -m venv .venv
)
if errorlevel 1 goto failed

:dependencies
".venv\Scripts\python.exe" -c "import flask, werkzeug" >nul 2>&1
if not errorlevel 1 goto launch
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

:launch
".venv\Scripts\python.exe" -X utf8 -m scripts.start_demo %*
if errorlevel 1 goto failed
popd
exit /b 0

:failed
echo.
echo MedHealth could not start. Check Python 3.11+ and the error above.
pause
popd
exit /b 1
