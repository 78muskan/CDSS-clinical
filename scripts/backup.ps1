$ErrorActionPreference = "Stop"

$project = Split-Path $PSScriptRoot -Parent
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

$backupRoot = Join-Path (
    Split-Path $project -Parent
) "CDSS-clinical-backups"

$destination = Join-Path $backupRoot $timestamp

New-Item -ItemType Directory -Force $destination | Out-Null

robocopy $project $destination /E /XJ /R:1 /W:1 `
    /XD .git .venv venv node_modules dist __pycache__ .pytest_cache `
    /XF .env ".env.*" secrets.toml "*.pem" "*.key" "*.log"

$result = $LASTEXITCODE

if ($result -ge 8) {
    throw "Backup failed. Robocopy exit code: $result"
}

Write-Host "`nBACKUP COMPLETED" -ForegroundColor Green
Write-Host "Location: $destination"

Get-ChildItem $destination -Directory |
    Select-Object Name |
    Format-Table -AutoSize
