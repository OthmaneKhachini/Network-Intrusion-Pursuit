@echo off
REM ============================================================
REM  Builds   dist\NetworkPursuit.exe   (double-click this file)
REM ============================================================
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py

echo [1/2] Installing pygame and pyinstaller ...
%PY% -m pip install pygame pyinstaller
if errorlevel 1 goto error

echo [2/2] Building the executable (1-3 minutes) ...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name NetworkPursuit main.py
if errorlevel 1 goto error

echo.
echo SUCCESS. Your program is here:  dist\NetworkPursuit.exe
pause
exit /b 0

:error
echo.
echo SOMETHING FAILED - read the red/last lines above.
echo Tip: run build_exe_debug.bat to see error messages from the program itself.
pause
exit /b 1
