param(
    [string]$TaskName = "Relatorio_Faturamento_Semanal_Data7",
    [string]$Horario = "18:05"
)

$ErrorActionPreference = "Stop"

$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$batPath = Join-Path $baseDir "executar_relatorio_faturamento_semanal.bat"

if (-not (Test-Path -LiteralPath $batPath)) {
    throw "Arquivo BAT não encontrado: $batPath"
}

$comando = "`"$batPath`""

schtasks /Create `
    /TN $TaskName `
    /TR $comando `
    /SC WEEKLY `
    /D FRI `
    /ST $Horario `
    /RL LIMITED `
    /F

Write-Host "Tarefa semanal agendada com sucesso: $TaskName toda sexta às $Horario"
