@echo off
chcp 65001 >nul
title BROOK - Share link
cd /d "%~dp0"
echo.
echo ===========================================================
echo  1) Keep the OTHER black window (run.bat) open.
echo  2) Below you will see a link like  https://xxxx.trycloudflare.com
echo     Send ONLY that link to your friend. No files needed.
echo  3) It works only while this window AND run.bat stay open.
echo ===========================================================
echo.
if not exist cloudflared.exe (
  echo Downloading cloudflared (one time, ~30 MB)...
  powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile 'cloudflared.exe'"
)
if not exist cloudflared.exe (
  echo [X] Download failed. Check your internet and try again.
  pause
  exit /b
)
cloudflared.exe tunnel --url http://127.0.0.1:5000
echo.
pause
