@echo off
setlocal
title Central de Relatorios - Rede Service
chcp 65001 >nul

:menu
cls
echo ============================================
echo        CENTRAL DE RELATORIOS REDE SERVICE
echo ============================================
echo.
echo  1 - Gerar PDF diario
echo  2 - Gerar PDF semanal
echo  3 - Abrir preview diario
echo  4 - Abrir preview semanal
echo  5 - Enviar diario por email
echo  6 - Enviar semanal por email
echo  0 - Sair
echo.
set /p OPCAO=Escolha uma opcao: 

if "%OPCAO%"=="1" call "%~dp0gerar_pdf_relatorio_diario.bat"
if "%OPCAO%"=="2" call "%~dp0gerar_pdf_relatorio_semanal.bat"
if "%OPCAO%"=="3" call "%~dp0testar_preview_relatorio.bat"
if "%OPCAO%"=="4" call "%~dp0testar_preview_relatorio_semanal.bat"
if "%OPCAO%"=="5" call "%~dp0executar_relatorio_faturamento_diario.bat"
if "%OPCAO%"=="6" call "%~dp0executar_relatorio_faturamento_semanal.bat"
if "%OPCAO%"=="0" exit /b 0

if not "%OPCAO%"=="1" if not "%OPCAO%"=="2" if not "%OPCAO%"=="3" if not "%OPCAO%"=="4" if not "%OPCAO%"=="5" if not "%OPCAO%"=="6" if not "%OPCAO%"=="0" (
    echo.
    echo Opcao invalida.
    timeout /t 2 >nul
)

goto menu
