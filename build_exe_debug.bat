@echo off
REM Same as build_exe.bat but WITH a black console window, so that you can see
REM error messages if the exe closes immediately. Output: dist\NetworkPursuit_debug.exe
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
%PY% -m pip install pygame pyinstaller
%PY% -m PyInstaller --noconfirm --clean --onefile --console --name NetworkPursuit_debug main.py
echo.
echo Done. Run dist\NetworkPursuit_debug.exe from a Command Prompt to read any error.
pause
