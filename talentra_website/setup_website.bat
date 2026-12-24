@echo off
rem One-time setup of MySQL for the website.  Usage: setup_website.bat [database]   (default: talentra)
setlocal
cd /d "%~dp0"
set "DB=%~1"
if "%DB%"=="" set "DB=talentra"

set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if exist "%PY%" goto found
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if exist "%PY%" goto found
echo Python was not found in %LOCALAPPDATA%\Programs\Python
echo Install it from https://www.python.org/downloads/ and start this file again.
pause
exit /b 1

:found
"%PY%" -c "import mysql.connector, cryptography" 2>nul
if errorlevel 1 (
  echo Installing two packages for Python, one time only...
  "%PY%" -m pip install mysql-connector-python cryptography
)
"%PY%" setup.py --database "%DB%"
echo.
pause
