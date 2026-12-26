@echo off
REM Builds ShelfSweeper.exe (single file, no console window).
REM Needs Python 3.9+ from python.org (with the "py" launcher).
cd /d "%~dp0"
echo Installing build tools and mutagen (audio tag / runtime support)...
py -m pip install --upgrade pyinstaller mutagen
if errorlevel 1 goto fail
REM An old ShelfSweeper.exe that is still open cannot be replaced ("Access is denied").
tasklist /FI "IMAGENAME eq ShelfSweeper.exe" 2>nul | find /I "ShelfSweeper.exe" >nul
if not errorlevel 1 (
  echo Closing the Shelf Sweeper that is still open...
  taskkill /IM ShelfSweeper.exe /F >nul 2>&1
  timeout /t 2 /nobreak >nul
)
if exist "dist\ShelfSweeper.exe" del /f /q "dist\ShelfSweeper.exe" >nul 2>&1
if exist "dist\ShelfSweeper.exe" (
  echo.
  echo Cannot replace dist\ShelfSweeper.exe - it is still in use.
  echo Close Shelf Sweeper ^(check Task Manager^), or wait for your antivirus to finish with it, then run this again.
  pause
  exit /b 1
)
echo Building...
py -m PyInstaller --onefile --windowed --name ShelfSweeper --icon assets\icon.ico --hidden-import mutagen shelf_sweeper.pyw
if errorlevel 1 goto fail
echo.
echo Done. Your program is:  %~dp0dist\ShelfSweeper.exe
pause
exit /b 0
:fail
echo.
echo Build failed - see the messages above.
pause
exit /b 1
