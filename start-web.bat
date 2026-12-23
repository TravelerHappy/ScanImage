@echo off
rem Double-click to run the ScanImage website on this computer only.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo First run: preparing Python. This can take a few minutes.
  py -3 -m venv .venv || goto nopython
)

".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r web\requirements.txt || goto failed

echo.
echo Website: http://127.0.0.1:8000
echo Keep this window open. Close it to stop the website.
echo.
start "" /min cmd /c "timeout /t 6 /nobreak >nul & start http://127.0.0.1:8000"
".venv\Scripts\python.exe" web\app.py
goto failed

:nopython
echo.
echo Python was not found. Install it from https://www.python.org/downloads/
echo then double-click this file again.
pause
exit /b 1

:failed
echo.
echo The website stopped. If you did not expect this, send a screenshot of this window.
pause
exit /b 1
