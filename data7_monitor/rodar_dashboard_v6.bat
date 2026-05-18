@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

set "ROOT_DIR=%~dp0"
set "APP_DIR=%ROOT_DIR%dashboard_os"
set "APP_FILE=%APP_DIR%\app_dashboard_os_v6.py"
set "PY_CMD="
set "PORT="

echo [ETAPA 1] Iniciando launcher
echo Caminho atual: %ROOT_DIR%
echo Hora de inicio: %DATE% %TIME%
echo Arquivo executado: %APP_FILE%
echo.

echo [ETAPA 2] Validando pasta do projeto
if not exist "%ROOT_DIR%" (
    echo FALHA: pasta raiz nao encontrada.
    pause
    exit /b 1
)
if not exist "%APP_DIR%" (
    echo FALHA: pasta do dashboard nao encontrada.
    pause
    exit /b 1
)
echo Pasta validada: "%APP_DIR%"
echo.

echo [ETAPA 3] Validando arquivo app_dashboard_os_v6.py
if not exist "%APP_FILE%" (
    echo FALHA: arquivo nao encontrado.
    echo "%APP_FILE%"
    pause
    exit /b 1
)
echo Arquivo validado: "%APP_FILE%"
echo.

echo [ETAPA 4] Encerrando processos antigos Streamlit/Python
call :CLEAN_STREAMLIT
echo Processos antigos tratados.
echo.

echo [ETAPA 5] Ativando .venv
call :SELECT_PYTHON
if not defined PY_CMD (
    echo FALHA: nao foi possivel selecionar o interpretador Python.
    pause
    exit /b 1
)
echo Ambiente ativo: %PY_CMD%
echo.

echo [ETAPA 6] Validando python instalado
if "%PY_CMD%"=="py -3" (
    py -3 --version
) else (
    "%PY_CMD%" --version
)
if errorlevel 1 (
    echo FALHA: python nao encontrado ou inacessivel.
    pause
    exit /b 1
)
echo Python validado.
echo.

echo [ETAPA 7] Validando Streamlit
if "%PY_CMD%"=="py -3" (
    py -3 -m streamlit --version
) else (
    "%PY_CMD%" -m streamlit --version
)
if errorlevel 1 (
    echo FALHA: Streamlit nao instalado neste ambiente.
    pause
    exit /b 1
)
echo Streamlit validado.
echo.

call :FINDPORT
if not defined PORT (
    echo FALHA: nao foi possivel definir uma porta livre.
    pause
    exit /b 1
)

echo [ETAPA 8] Iniciando Streamlit
echo Porta selecionada: %PORT%
echo Preview disponivel em: http://localhost:%PORT%
echo [INFO] O app exibira logs de filtros e auditoria no terminal abaixo.
pushd "%APP_DIR%"
if "%PY_CMD%"=="py -3" (
    py -3 -m streamlit run "%APP_FILE%" --server.port %PORT%
) else (
    "%PY_CMD%" -m streamlit run "%APP_FILE%" --server.port %PORT%
)
set "EXIT_CODE=%errorlevel%"
popd

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERRO CRITICO] Streamlit retornou erro ao iniciar.
    echo Hora do erro: %DATE% %TIME%
    pause
    exit /b %EXIT_CODE%
)

echo.
echo [ETAPA 8] Preview disponivel.
pause
endlocal
exit /b 0

:SELECT_PYTHON
set "PY_CMD="
if exist "%ROOT_DIR%.venv\Scripts\activate.bat" (
    call "%ROOT_DIR%.venv\Scripts\activate.bat"
    set "PY_CMD=python"
    exit /b 0
)
if exist "%ROOT_DIR%venv\Scripts\activate.bat" (
    call "%ROOT_DIR%venv\Scripts\activate.bat"
    set "PY_CMD=python"
    exit /b 0
)
set "PY_CMD=py -3"
echo Aviso: nenhuma venv local encontrada. Usando py -3.
exit /b 0

:CLEAN_STREAMLIT
taskkill /F /IM streamlit.exe >nul 2>nul
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -match 'streamlit' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>nul
if exist "%USERPROFILE%\.streamlit\cache" (
    rmdir /s /q "%USERPROFILE%\.streamlit\cache"
)
exit /b 0

:FINDPORT
set "PORT="
for /f %%P in ('powershell -NoProfile -Command "$p=8501; while (Test-NetConnection -ComputerName 127.0.0.1 -Port $p -InformationLevel Quiet) { $p++ }; Write-Output $p"') do set "PORT=%%P"
exit /b 0
