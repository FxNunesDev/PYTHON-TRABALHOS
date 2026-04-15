@echo off
setlocal
title Gerar PDF Semanal - Rede Service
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
echo Gerando PDF semanal do relatorio...
echo.
"%PYTHON_EXE%" "%SCRIPT_PY%" --mode semanal --layout cards

if errorlevel 1 (
    echo.
    echo A geracao do PDF semanal falhou. Verifique a mensagem acima.
    pause
    exit /b 1
)

echo.
echo PDF semanal gerado com sucesso.
pause
endlocal
