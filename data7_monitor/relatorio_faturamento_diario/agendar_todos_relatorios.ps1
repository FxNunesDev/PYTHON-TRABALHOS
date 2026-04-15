param(
    [string]$HorarioDiario = "18:05",
    [string]$HorarioSemanal = "18:05"
)

$ErrorActionPreference = "Stop"

$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$scriptDiario = Join-Path $baseDir "agendar_relatorio_faturamento_diario.ps1"
$scriptSemanal = Join-Path $baseDir "agendar_relatorio_faturamento_semanal.ps1"

if (-not (Test-Path -LiteralPath $scriptDiario)) {
    throw "Arquivo não encontrado: $scriptDiario"
}

if (-not (Test-Path -LiteralPath $scriptSemanal)) {
    throw "Arquivo não encontrado: $scriptSemanal"
}

powershell -ExecutionPolicy Bypass -File $scriptDiario -Horario $HorarioDiario
powershell -ExecutionPolicy Bypass -File $scriptSemanal -Horario $HorarioSemanal

Write-Host "Agendamentos configurados com sucesso."
