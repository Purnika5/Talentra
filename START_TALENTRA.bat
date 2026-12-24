@echo off
rem Double-click this file to start the Talentra website with the test database talentra_smoke.
title Talentra website
cd /d "%~dp0talentra_website"
echo Stopping an older copy of the website, if one is running...
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%%'\" | Where-Object { $_.CommandLine -like '*server.py*--database*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo.
echo Type the password of the MySQL user talentra_app and press Enter.
echo Nothing is shown while you type. That is normal.
echo.
call start_website.bat talentra_smoke
