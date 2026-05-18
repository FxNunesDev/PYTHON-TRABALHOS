@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

set "ROOT=%~dp0"
set "APP=%ROOT%dashboard_os\app_dashboard_os_v6.py"
set "REVIEW=%ROOT%diagnosticos\review_dashboard.py"
set "VIEW_SQL=%ROOT%diagnosticos\inspecionar_view_dashboard_faturamento_os.py"
set "PY_CMD="
set "PORT="

:MENU
cls
echo ==================================================
echo   Data7 - Analise do Dashboard OS v6 atual
echo   Base fiscal oficial e placa habilitadas
echo ==================================================
echo   Caminho atual: %ROOT%
echo   Script ativo: %APP%
echo   Hora atual: %DATE% %TIME%
echo.
echo 1 - Abrir dashboard Streamlit v6 atual
echo 2 - Rodar review de consistencia
echo 3 - Inspecionar definicao da view oficial
echo 4 - Validar sintaxe do dashboard
echo 5 - Sair
echo.
set /p OPCAO=Escolha uma opcao:

if "%OPCAO%"=="1" goto DASHBOARD
if "%OPCAO%"=="2" goto REVIEW
if "%OPCAO%"=="3" goto VIEW
if "%OPCAO%"=="4" goto SYNTAX
if "%OPCAO%"=="5" goto END
goto MENU

:DASHBOARD
echo.
echo [ETAPA 1] Iniciando launcher
echo [ETAPA 2] Validando pasta do projeto
if not exist "%ROOT%" (
    echo FALHA: pasta raiz nao encontrada.
    pause
    goto MENU
)
if not exist "%ROOT%dashboard_os" (
    echo FALHA: pasta dashboard_os nao encontrada.
    pause
    goto MENU
)
echo [ETAPA 3] Validando arquivo app_dashboard_os_v6.py
if not exist "%APP%" (
    echo FALHA: arquivo nao encontrado.
    echo "%APP%"
    pause
    goto MENU
)
echo [ETAPA 4] Encerrando processos antigos Streamlit/Python
call :CLEAN_STREAMLIT
echo [ETAPA 5] Ativando .venv
call :SELECT_PYTHON
echo Ambiente ativo: %PY_CMD%
echo [ETAPA 6] Validando python instalado
if "%PY_CMD%"=="py -3" (
    py -3 --version
) else (
    "%PY_CMD%" --version
)
if errorlevel 1 (
    echo FALHA: python nao encontrado ou inacessivel.
    pause
    goto MENU
)
echo [ETAPA 7] Validando Streamlit
if "%PY_CMD%"=="py -3" (
    py -3 -m streamlit --version
) else (
    "%PY_CMD%" -m streamlit --version
)
if errorlevel 1 (
    echo FALHA: Streamlit nao instalado neste ambiente.
    pause
    goto MENU
)
call :FINDPORT
if not defined PORT (
    echo FALHA: nao foi possivel definir uma porta livre.
    pause
    goto MENU
)
echo [ETAPA 8] Iniciando Streamlit
echo Porta selecionada: %PORT%
echo Preview disponivel em: http://localhost:%PORT%
echo [INFO] O app exibira logs de filtros e auditoria no terminal abaixo.
pushd "%ROOT%dashboard_os"
if "%PY_CMD%"=="py -3" (
    py -3 -m streamlit run "%APP%" --server.port %PORT%
) else (
    "%PY_CMD%" -m streamlit run "%APP%" --server.port %PORT%
)
set "EXIT_CODE=%errorlevel%"
popd
if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERRO CRITICO] Streamlit retornou erro ao iniciar.
    echo Hora do erro: %DATE% %TIME%
    pause
    goto MENU
)
echo.
echo Preview disponivel.
pause
goto MENU

:REVIEW
echo.
echo [ETAPA 1] Iniciando review de consistencia
call :SELECT_PYTHON
echo Ambiente ativo: %PY_CMD%
if "%PY_CMD%"=="py -3" (
    py -3 "%REVIEW%"
) else (
    "%PY_CMD%" "%REVIEW%"
)
if errorlevel 1 (
    echo FALHA: review_dashboard retornou erro.
    echo Hora do erro: %DATE% %TIME%
    pause
    goto MENU
)
pause
goto MENU

:VIEW
echo.
echo [ETAPA 1] Inspecionando view oficial
call :SELECT_PYTHON
echo Ambiente ativo: %PY_CMD%
if "%PY_CMD%"=="py -3" (
    py -3 "%VIEW_SQL%"
) else (
    "%PY_CMD%" "%VIEW_SQL%"
)
if errorlevel 1 (
    echo FALHA: inspecao da view retornou erro.
    echo Hora do erro: %DATE% %TIME%
    pause
    goto MENU
)
pause
goto MENU

:SYNTAX
echo.
echo [ETAPA 1] Validando sintaxe do dashboard
call :SELECT_PYTHON
echo Script ativo: %APP%
echo Ambiente ativo: %PY_CMD%
if "%PY_CMD%"=="py -3" (
    py -3 -m py_compile "%APP%"
) else (
    "%PY_CMD%" -m py_compile "%APP%"
)
if errorlevel 1 (
    echo FALHA: validacao de sintaxe retornou erro.
    echo Hora do erro: %DATE% %TIME%
    pause
    goto MENU
)
pause
goto MENU

:END
endlocal
exit /b 0

:SELECT_PYTHON
set "PY_CMD="
if exist "%ROOT%.venv\Scripts\activate.bat" (
    call "%ROOT%.venv\Scripts\activate.bat"
    set "PY_CMD=python"
    exit /b 0
)
if exist "%ROOT%venv\Scripts\activate.bat" (
    call "%ROOT%venv\Scripts\activate.bat"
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
for /f %%P in ('powershell -NoProfile -Command "$p=8508; while (Test-NetConnection -ComputerName 127.0.0.1 -Port $p -InformationLevel Quiet) { $p++ }; Write-Output $p"') do set "PORT=%%P"
exit /b 0
