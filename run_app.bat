@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="

REM Use a virtual environment included beside the project, if present.
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

REM Fallback for the developer's existing PyCharm environment.
if not defined PYTHON_EXE if exist "C:\Users\gnana\PycharmProjects\PythonProject7\.venv\Scripts\python.exe" set "PYTHON_EXE=C:\Users\gnana\PycharmProjects\PythonProject7\.venv\Scripts\python.exe"

REM Otherwise use the Windows Python launcher.
if not defined PYTHON_EXE (
    py -c "import sys" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=py"
)

if not defined PYTHON_EXE (
    echo Python was not found. Install Python from python.org and try again.
    pause
    exit /b 1
)

%PYTHON_EXE% -c "import streamlit" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    %PYTHON_EXE% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Package installation failed. Check your internet connection.
        pause
        exit /b 1
    )
)

echo Starting the Elevated Project Production Control dashboard...
%PYTHON_EXE% -m streamlit run app.py
pause
