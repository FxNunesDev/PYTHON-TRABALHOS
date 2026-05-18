@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title Data7 - Analise do Dashboard Receber v1

set "ROOT_DIR=%~dp0"
set "APP_DIR=%ROOT_DIR%dashboard_financeiro"
set "APP_FILE=%APP_DIR%\app_dashboard_receber_v1.py"
set "PY_CMD="
set "PORT=8510"

echo ==================================================
echo ETAPA 1 - Iniciando launcher de analise
echo Hora de inicio: %date% %time%
echo Caminho atual : %ROOT_DIR%
echo App alvo      : %APP_FILE%
for %%F in ("%APP_FILE%") do echo Data de modificacao: %%~tF
echo ==================================================
echo.
echo Aviso: os logs de filtros e auditoria serao exibidos abaixo.
echo.

echo ETAPA 2 - Validando pasta do projeto
if not exist "%APP_DIR%" (
    echo ERRO: pasta nao encontrada: "%APP_DIR%"
    pause
    exit /b 1
)
echo OK
echo.

echo ETAPA 3 - Validando arquivo app_dashboard_receber_v1.py
if not exist "%APP_FILE%" (
    echo ERRO: arquivo nao encontrado: "%APP_FILE%"
    pause
    exit /b 1
)
echo OK
echo.

echo ETAPA 4 - Encerrando processos antigos Streamlit/Python
taskkill /F /IM streamlit.exe >nul 2>nul
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -match 'streamlit' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>nul
echo OK
echo.

echo ETAPA 5 - Limpando cache do Streamlit
if exist "%USERPROFILE%\.streamlit\cache" (
    rmdir /s /q "%USERPROFILE%\.streamlit\cache"
    echo Cache removido
) else (
    echo Cache nao encontrado
)
echo.

echo ETAPA 6 - Limpando pycache
if exist "%APP_DIR%\__pycache__" (
    rmdir /s /q "%APP_DIR%\__pycache%"
    echo pycache removido em %APP_DIR%
) else (
    echo pycache nao encontrado em %APP_DIR%
)
echo.

echo ETAPA 7 - Ativando .venv
if exist "%ROOT_DIR%.venv\Scripts\activate.bat" (
    call "%ROOT_DIR%.venv\Scripts\activate.bat"
    set "PY_CMD=python"
    echo .venv ativada
) else if exist "%ROOT_DIR%venv\Scripts\activate.bat" (
    call "%ROOT_DIR%venv\Scripts\activate.bat"
    set "PY_CMD=python"
    echo venv ativada
) else (
    set "PY_CMD=py -3"
    echo AVISO: nenhuma venv encontrada, usando py -3
)
echo.

echo ETAPA 8 - Validando Python/Streamlit
if "%PY_CMD%"=="py -3" (
    py -3 --version
) else (
    python --version
)
if errorlevel 1 (
    echo ERRO: python nao encontrado ou nao inicializado corretamente.
    pause
    exit /b 1
)
echo OK
echo.
if "%PY_CMD%"=="py -3" (
    py -3 -m streamlit --version
) else (
    python -m streamlit --version
)
if errorlevel 1 (
    echo ERRO: Streamlit nao instalado no ambiente ativo.
    pause
    exit /b 1
)
echo OK
echo.

echo ETAPA 9 - Rodando app atualizado
for /f %%P in ('powershell -NoProfile -Command "$p=%PORT%; while (Test-NetConnection -ComputerName 127.0.0.1 -Port $p -InformationLevel Quiet) { $p++ }; Write-Output $p"') do set "PORT=%%P"
echo Porta selecionada: !PORT!
echo Execucao: !PY_CMD! -m streamlit run "%APP_FILE%" --server.port !PORT!
echo Preview visual disponivel em breve.
echo.

if "%PY_CMD%"=="py -3" (
    py -3 -m streamlit run "%APP_FILE%" --server.port !PORT!
) else (
    python -m streamlit run "%APP_FILE%" --server.port !PORT!
)

if errorlevel 1 (
    echo.
    echo ERRO: falha ao iniciar o servidor Streamlit.
    echo Hora do erro: %date% %time%
    pause
)

endlocal
