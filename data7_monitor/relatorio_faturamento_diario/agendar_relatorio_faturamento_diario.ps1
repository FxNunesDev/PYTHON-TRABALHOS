param(
    [string]$TaskName = "Relatorio_Faturamento_Diario_Data7",
    [string]$Horario = "18:05"
)

$ErrorActionPreference = "Stop"

$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$batPath = Join-Path $baseDir "executar_relatorio_faturamento_diario.bat"

if (-not (Test-Path -LiteralPath $batPath)) {
    throw "Arquivo BAT não encontrado: $batPath"
}

$comando = "`"$batPath`""

schtasks /Create `
    /TN $TaskName `
    /TR $comando `
    /SC DAILY `
    /ST $Horario `
    /RL LIMITED `
    /F

Write-Host "Tarefa agendada com sucesso: $TaskName às $Horario"
