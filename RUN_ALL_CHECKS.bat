@echo off
rem Upgrades the database, then runs all checks on this computer: rule tests, data check, speed, backup. It can be run again.
rem Usage: RUN_ALL_CHECKS.bat [database]   (default: talentra_smoke, the small test database)
setlocal
title Talentra checks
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
echo Checking the database %DB%.
echo Type the password of the MySQL user root (the one of MySQL Workbench) and press Enter.
echo.
"%PY%" run_all.py %DB%
echo.
pause
