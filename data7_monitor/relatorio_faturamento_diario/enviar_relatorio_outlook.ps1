param(
    [Parameter(Mandatory = $true)][string]$To,
    [string]$Cc = "",
    [Parameter(Mandatory = $true)][string]$Subject,
    [Parameter(Mandatory = $true)][string]$HtmlBodyPath,
    [string]$Attachments = ""
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $HtmlBodyPath)) {
    throw "Arquivo HTML não encontrado: $HtmlBodyPath"
}

$htmlBody = Get-Content -LiteralPath $HtmlBodyPath -Raw -Encoding UTF8

try {
    $outlook = [Runtime.InteropServices.Marshal]::GetActiveObject("Outlook.Application")
} catch {
    $outlook = $null
}

if (-not $outlook) {
    try {
        $outlook = New-Object -ComObject Outlook.Application
    } catch {
        $outlookExe = Join-Path $env:ProgramFiles "Microsoft Office\\root\\Office16\\OUTLOOK.EXE"
        if (-not (Test-Path -LiteralPath $outlookExe)) {
            $outlookExe = Join-Path ${env:ProgramFiles(x86)} "Microsoft Office\\root\\Office16\\OUTLOOK.EXE"
        }
        if (Test-Path -LiteralPath $outlookExe) {
            Start-Process -FilePath $outlookExe | Out-Null
            Start-Sleep -Seconds 5
            $outlook = [Runtime.InteropServices.Marshal]::GetActiveObject("Outlook.Application")
        } else {
            throw
        }
    }
}

$mail = $outlook.CreateItem(0)
$mail.To = $To
$mail.CC = $Cc
$mail.Subject = $Subject
$mail.HTMLBody = $htmlBody

if ($Attachments) {
    $Attachments.Split(";") | ForEach-Object {
        $path = $_.Trim()
        if ($path -and (Test-Path -LiteralPath $path)) {
            [void]$mail.Attachments.Add($path)
        }
    }
}

$mail.Send()
