$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot

Set-Location $root

$python = Join-Path `
    $root ".venv\Scripts\python.exe"

$results = Join-Path $root "test_results"

New-Item -ItemType Directory `
    -Force $results | Out-Null

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"

$log = Join-Path `
    $results "final-tests-$stamp.txt"

$summary = @()

function Invoke-TestStage {

    param(

        [string]$Name,

        [scriptblock]$Command

    )

    Write-Host "`n===== $Name =====" `
        -ForegroundColor Cyan

    $timer = [System.Diagnostics.Stopwatch]::StartNew()

    try {

        & $Command

        if ($LASTEXITCODE -ne 0) {

            throw "Exit code: $LASTEXITCODE"

        }

        $timer.Stop()

        $script:summary += [PSCustomObject]@{

            stage = $Name

            status = "PASSED"

            elapsed_seconds = [Math]::Round(
                $timer.Elapsed.TotalSeconds, 3
            )

        }

        Write-Host "PASSED: $Name" `
            -ForegroundColor Green

    } catch {

        $timer.Stop()

        $script:summary += [PSCustomObject]@{

            stage = $Name

            status = "FAILED"

            elapsed_seconds = [Math]::Round(
                $timer.Elapsed.TotalSeconds, 3
            )

        }

        throw

    }

}

Start-Transcript -Path $log

try {

    Invoke-TestStage "Existing Security Tests" {

        & $python -m pytest `
            tests\test_security.py `
            --junitxml=test_results/security.xml -q

    }

    Invoke-TestStage "Existing PDF Report Tests" {

        & $python -m pytest `
            tests\test_reports.py `
            --junitxml=test_results/reports.xml -q

    }

    Invoke-TestStage "Existing RAG Evaluation Tests" {

        & $python -m pytest `
            tests\test_evaluation.py `
            --junitxml=test_results/evaluation.xml -q

    }

    Invoke-TestStage "Existing Performance Tests" {

        & $python -m pytest `
            tests\test_performance.py `
            --junitxml=test_results/performance.xml -q

    }

    Invoke-TestStage "Backend Integration Tests" {

        & $python -m pytest `
            tests\integration `
            --junitxml=test_results/integration.xml -v

    }

    Invoke-TestStage "Streamlit Tests" {

        Push-Location research_dashboard

        try {

            & $python -m pytest tests `
                "--junitxml=$results\streamlit.xml" -q

        } finally {

            Pop-Location

        }

    }

    Invoke-TestStage "React Production Build" {

        Push-Location frontend

        try {

            npm.cmd run build

        } finally {

            Pop-Location

        }

    }

    Invoke-TestStage "React Playwright Tests" {

        Push-Location frontend

        try {

            npm.cmd run test:e2e

        } finally {

            Pop-Location

        }

    }

    Invoke-TestStage "Docker Compose Validation" {

        docker compose config --quiet

    }

    Write-Host "`nALL REQUIRED TEST STAGES PASSED" `
        -ForegroundColor Green

} finally {

    $summary | Format-Table -AutoSize

    $summary |
        ConvertTo-Json -Depth 5 |
        Set-Content `
            (Join-Path $results "final-summary.json") `
            -Encoding utf8

    Stop-Transcript

}
