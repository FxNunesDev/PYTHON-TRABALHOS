@echo off
setlocal
title Gerador Relatorio - Rede Service
chcp 65001 >nul

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"
set "PYTHONW_EXE=%SCRIPT_DIR%..\..\.venv\Scripts\pythonw.exe"
set "PYTHON_EXE=%SCRIPT_DIR%..\..\.venv\Scripts\python.exe"
set "SCRIPT_PY=%SCRIPT_DIR%gerador_relatorio_gui.py"

if not exist "%SCRIPT_PY%" (
    echo.
    echo Script da interface nao encontrado:
    echo %SCRIPT_PY%
    pause
    exit /b 1
)

if exist "%PYTHONW_EXE%" (
    start "" "%PYTHONW_EXE%" "%SCRIPT_PY%"
    exit /b 0
)

if exist "%PYTHON_EXE%" (
    start "" "%PYTHON_EXE%" "%SCRIPT_PY%"
    exit /b 0
)

echo.
echo Python da .venv nao encontrado.
pause
endlocal
