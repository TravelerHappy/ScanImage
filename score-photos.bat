@echo off
rem Double-click to score the photos in real-photos\photo-test on this computer only.
rem To score another folder, drag it onto this file.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo First run: preparing Python. This can take a few minutes.
  py -3.13 -m venv .venv 2>nul || py -3.14 -m venv .venv 2>nul || py -3.12 -m venv .venv 2>nul || goto nopython
)

".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r web\requirements.txt || goto failed
rem Only needed for HEIC photos from an iPhone, so carry on without it.
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check pillow-heif==1.9.0 2>nul

echo.
echo Scoring the photos. This takes about 3 seconds for each photo.
echo.
if "%~1"=="" (".venv\Scripts\python.exe" web\score_photos.py) else (".venv\Scripts\python.exe" web\score_photos.py "%~1")
echo.
pause
exit /b 0

:nopython
echo.
echo Python 3.13 was not found. Install it from https://www.python.org/downloads/latest/python3.13
echo then double-click this file again.
pause
exit /b 1

:failed
echo.
echo Something went wrong. Send a screenshot of this window.
pause
exit /b 1
