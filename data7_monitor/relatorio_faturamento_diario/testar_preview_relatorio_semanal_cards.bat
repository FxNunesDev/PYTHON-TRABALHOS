@echo off
setlocal
title Preview Semanal Cards - Rede Service
chcp 65001 >nul

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"
set "PYTHON_EXE=%SCRIPT_DIR%..\..\.venv\Scripts\python.exe"
set "SCRIPT_PY=%SCRIPT_DIR%enviar_faturamento_diario.py"

if not exist "%PYTHON_EXE%" (
    echo.
    echo Python da .venv nao encontrado:
    echo %PYTHON_EXE%
    pause
    exit /b 1
)

if not exist "%SCRIPT_PY%" (
    echo.
    echo Script Python nao encontrado:
    echo %SCRIPT_PY%
    pause
    exit /b 1
)

echo.
echo Abrindo preview semanal em cards...
echo.
"%PYTHON_EXE%" "%SCRIPT_PY%" --mode semanal --layout cards --preview

if errorlevel 1 (
    echo.
    echo O preview semanal em cards falhou. Verifique a mensagem acima.
    pause
    exit /b 1
)

echo.
echo Preview semanal em cards concluido.
pause
endlocal
