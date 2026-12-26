@echo off
REM Installs mutagen, which Shelf Sweeper uses to read audio tags and running times.
cd /d "%~dp0"
py -m pip install --upgrade -r requirements.txt
if errorlevel 1 (
  echo.
  echo Install failed. Is Python installed from python.org, with the "py" launcher?
) else (
  echo.
  echo Done. Double-click shelf_sweeper.pyw to start Shelf Sweeper.
)
pause
