@echo off
setlocal
title Envio Diario - Rede Service
chcp 65001 >nul

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"
set "PYTHON_EXE=%SCRIPT_DIR%..\..\.venv\Scripts\python.exe"
set "SCRIPT_PY=%SCRIPT_DIR%enviar_faturamento_diario.py"
set "LOG_FILE=%SCRIPT_DIR%log_envio_diario.txt"

echo ================================================== >> "%LOG_FILE%"
echo Inicio: %date% %time% >> "%LOG_FILE%"
echo SCRIPT_DIR=%SCRIPT_DIR% >> "%LOG_FILE%"
echo PYTHON_EXE=%PYTHON_EXE% >> "%LOG_FILE%"
echo SCRIPT_PY=%SCRIPT_PY% >> "%LOG_FILE%"

if not exist "%PYTHON_EXE%" (
    echo Python da .venv nao encontrado: %PYTHON_EXE% >> "%LOG_FILE%"
    exit /b 1
)

if not exist "%SCRIPT_PY%" (
    echo Script Python nao encontrado: %SCRIPT_PY% >> "%LOG_FILE%"
    exit /b 1
)

echo Executando Python... >> "%LOG_FILE%"
"%PYTHON_EXE%" "%SCRIPT_PY%" --layout cards --send-email >> "%LOG_FILE%" 2>&1

set "EXIT_CODE=%ERRORLEVEL%"
echo EXIT_CODE=%EXIT_CODE% >> "%LOG_FILE%"
echo Fim: %date% %time% >> "%LOG_FILE%"

endlocal
exit /b %EXIT_CODE%