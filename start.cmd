@echo off
setlocal
cd /d "%~dp0"

rem Find a Python interpreter. Prefer the Windows py launcher.
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo Python 3.11+ was not found on PATH.
    echo Install it from https://www.python.org/downloads/ and tick
    echo "Add python.exe to PATH", then run this file again.
    echo.
    pause
    exit /b 1
)

rem Install backend dependencies on first run.
%PY% -c "import fastapi, uvicorn, cryptography" >nul 2>nul
if errorlevel 1 (
    echo Installing backend dependencies. This may take a minute...
    %PY% -m pip install --disable-pip-version-check -r "webapp\backend\requirements.txt"
    if errorlevel 1 (
        echo.
        echo Dependency install failed. Check the messages above.
        pause
        exit /b 1
    )
)

echo.
echo Starting FORMA. A browser tab should open at http://127.0.0.1:8000/
echo If it does not, open that address yourself. Press Ctrl+C to stop.
echo.
%PY% "start.py"
echo.
echo The service has stopped.
pause
