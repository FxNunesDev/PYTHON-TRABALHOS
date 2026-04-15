param()

$ErrorActionPreference = "Stop"

$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent (Split-Path -Parent $baseDir)
$desktop = [Environment]::GetFolderPath("Desktop")

$pythonw = Join-Path $rootDir ".venv\Scripts\pythonw.exe"
$python = Join-Path $rootDir ".venv\Scripts\python.exe"
$script = Join-Path $baseDir "gerador_relatorio_gui.py"
$icon = Join-Path $baseDir "assets\rede_service.ico"
$shortcutPath = Join-Path $desktop "Gerador Relatorio - Rede Service.lnk"

if (-not (Test-Path -LiteralPath $script)) {
    throw "Script da interface nao encontrado: $script"
}

$target = if (Test-Path -LiteralPath $pythonw) { $pythonw } elseif (Test-Path -LiteralPath $python) { $python } else { throw "Python da .venv nao encontrado." }

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $target
$shortcut.Arguments = "`"$script`""
$shortcut.WorkingDirectory = $baseDir
if (Test-Path -LiteralPath $icon) {
    $shortcut.IconLocation = "$icon,0"
}
$shortcut.Description = "Gerador de Relatorios Rede Service"
$shortcut.Save()

Write-Host "Atalho criado ou atualizado em: $shortcutPath"
