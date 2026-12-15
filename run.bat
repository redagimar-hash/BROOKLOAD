@echo off
chcp 65001 >nul
title BROOK Downloader
cd /d "%~dp0"

if not exist "requirements.txt" (
  echo.
  echo [X] Files not found. Extract the WHOLE zip first:
  echo     right-click brook-downloader.zip  then  Extract All / Extract to brook-downloader
  echo     then run run.bat from the extracted folder.
  echo.
  pause
  exit /b
)

set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY (
  for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY="%%D\python.exe""
)
if not defined PY (
  python --version >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo.
  echo [X] Python not found. Install it from https://www.python.org/downloads/
  echo     and tick "Add Python to PATH" on the first screen.
  echo.
  pause
  exit /b
)

if exist venv if not exist venv\Scripts\python.exe rmdir /s /q venv
if not exist venv\Scripts\python.exe (
  echo Creating environment...
  %PY% -m venv venv
)
if not exist venv\Scripts\python.exe (
  echo [X] Could not create the environment. Send a screenshot of this window to Claude.
  pause
  exit /b
)

echo Installing / updating (first time takes 1-2 minutes)...
venv\Scripts\python.exe -m pip install -q -r requirements.txt
venv\Scripts\python.exe -m pip install -q -U yt-dlp

start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:5000"
echo.
echo ===== BROOK is running at http://127.0.0.1:5000  (keep this window open) =====
venv\Scripts\python.exe app.py
echo.
echo Server stopped. If there is a red error above, send a screenshot to Claude.
pause
