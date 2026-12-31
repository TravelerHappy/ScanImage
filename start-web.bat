@echo off
rem Double-click to run the ScanImage website on this computer only.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo First run: preparing Python. This can take a few minutes.
  py -3.13 -m venv .venv 2>nul || py -3.14 -m venv .venv 2>nul || py -3.12 -m venv .venv 2>nul || goto nopython
)

".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r web\requirements.txt || goto failed

echo.
echo Website: http://127.0.0.1:8000
echo Loading the models. The browser opens by itself when they are ready.
echo Keep this window open. Close it to stop the website.
echo.
".venv\Scripts\python.exe" web\app.py --open
goto failed

:nopython
echo.
echo Python 3.13 was not found. Install it from https://www.python.org/downloads/latest/python3.13
echo then double-click this file again.
pause
exit /b 1

:failed
echo.
echo The website stopped. If you did not expect this, send a screenshot of this window.
pause
exit /b 1
