$ErrorActionPreference = "Stop"

Set-Location (Split-Path $PSScriptRoot -Parent)

Write-Host "`n========== PROJECT AUDIT ==========" -ForegroundColor Cyan

Write-Host "`nPROJECT DIRECTORY"
Get-Location

Write-Host "`nPYTHON ENVIRONMENT"

$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"

if (Test-Path $python) {
    & $python --version
} else {
    throw "Virtual environment Python not found"
}

Write-Host "`nGIT STATUS"

git status --short
git branch --show-current
git log -5 --oneline

Write-Host "`nBACKEND MODULES"

$modules = @(
    "backend\ingest.py",
    "backend\chunking.py",
    "backend\embeddings.py",
    "backend\retrieval.py",
    "backend\generator.py",
    "backend\api.py",
    "backend\db.py"
)

foreach ($module in $modules) {
    if (Test-Path $module) {
        $file = Get-Item $module

        if ($file.Length -eq 0) {
            Write-Host "$module : EMPTY" -ForegroundColor Yellow
        } else {
            Write-Host "$module : $($file.Length) bytes" -ForegroundColor Green

            Select-String -Path $module -Pattern '^\s*(async\s+)?def\s+\w+|^\s*class\s+\w+' |
                ForEach-Object {
                    $match = [regex]::Match(
                        $_.Line,
                        '(?:async\s+)?def\s+\w+|class\s+\w+'
                    )

                    Write-Host "  $($match.Value)"
                }
        }
    } else {
        Write-Host "$module : NOT FOUND" -ForegroundColor Yellow
    }
}

Write-Host "`nFASTAPI ROUTES"

if (Test-Path backend\api.py) {
    Select-String -Path backend\api.py -Pattern '@(app|router)\.(get|post|put|patch|delete)\(' |
        ForEach-Object {
            $match = [regex]::Match(
                $_.Line,
                '@(?:app|router)\.(?:get|post|put|patch|delete)\(["''][^"'']*["'']'
            )

            if ($match.Success) {
                Write-Host $match.Value
            }
        }
}

Write-Host "`nMEDICAL PDF FILES"

$pdfs = @(Get-ChildItem data\raw -Filter *.pdf -File -ErrorAction SilentlyContinue)

Write-Host "PDF count: $($pdfs.Count)"

$pdfs |
    Select-Object Name, Length |
    Format-Table -AutoSize

Write-Host "`nGENERATED DATA FILES"

foreach ($folder in @(
    "data\processed",
    "data\chunks",
    "data\embeddings"
)) {
    if (Test-Path $folder) {
        Write-Host "`n$folder"

        Get-ChildItem $folder -File |
            Select-Object Name, Length |
            Format-Table -AutoSize
    }
}

Write-Host "`nDATABASE INVENTORY"

if (Test-Path database) {
    Get-ChildItem database -File |
        Select-Object Name, Length |
        Format-Table -AutoSize
}

Write-Host "`nFRONTEND STATUS"

foreach ($file in @(
    "frontend\app.py",
    "frontend\package.json",
    "frontend\src\App.tsx",
    "frontend\src\main.tsx",
    "frontend\src\index.css",
    "research_dashboard\app.py"
)) {
    if (Test-Path $file) {
        $item = Get-Item $file
        Write-Host "$file : $($item.Length) bytes"
    } else {
        Write-Host "$file : NOT FOUND"
    }
}

Write-Host "`nNODE.JS AND NPM"

if (Get-Command node -ErrorAction SilentlyContinue) {
    node --version
} else {
    Write-Host "Node.js not installed"
}

if (Get-Command npm.cmd -ErrorAction SilentlyContinue) {
    npm.cmd --version
}

Write-Host "`nDEPENDENCY CHECK"

& $python -m pip check

Write-Host "`nSECRET FILE PROTECTION"

if (Test-Path .env) {
    Write-Host ".env exists. Contents hidden."
} else {
    Write-Host ".env not found"
}

git check-ignore .env

$tracked = @(git ls-files)

if ($tracked -contains ".env") {
    Write-Host "WARNING: .env is tracked by Git" -ForegroundColor Red
} else {
    Write-Host ".env is not tracked" -ForegroundColor Green
}

Write-Host "`n========== AUDIT COMPLETED ==========" -ForegroundColor Cyan
