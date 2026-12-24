@echo off
rem Adds the rules and tables that the hackathon docket asks for. All rows are kept. It can be run again.
rem Usage: UPGRADE_DATABASE.bat [database]   (default: talentra_smoke, the small test database)
setlocal
title Talentra database upgrade
cd /d "%~dp0docket\tools"
set "DB=%~1"
if "%DB%"=="" set "DB=talentra_smoke"

set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if exist "%PY%" goto found
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if exist "%PY%" goto found
echo Python was not found in %LOCALAPPDATA%\Programs\Python
pause
exit /b 1

:found
"%PY%" -c "import mysql.connector, cryptography" 2>nul
if errorlevel 1 "%PY%" -m pip install mysql-connector-python cryptography
echo Upgrading the database %DB%.
echo Type the password of the MySQL user root (the one of MySQL Workbench) and press Enter.
echo.
"%PY%" docket_tool.py upgrade --database %DB%
echo.
pause
