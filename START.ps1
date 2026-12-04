$ErrorActionPreference = "Stop"

$coffeeops = $PSScriptRoot
$root = Split-Path $coffeeops -Parent
$sentinel = Join-Path $root "explorer_sentinel"

function Assert-ExitCode {
    param([string]$Step)

    if ($LASTEXITCODE -ne 0) {
        throw "FAIL: $Step"
    }
}

function New-RandomHex {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()

    try {
        $rng.GetBytes($bytes)
        return ([BitConverter]::ToString($bytes)).Replace("-", "").ToLowerInvariant()
    }
    finally {
        $rng.Dispose()
    }
}

Write-Host "=== CoffeeOps Deployment ===" -ForegroundColor Cyan

if (-not (Test-Path "$sentinel\compose.coffeeops.yaml")) {
    throw "Explorer Sentinel integration is missing."
}

docker info --format '{{.ServerVersion}}'
Assert-ExitCode "Docker Engine"

docker compose version
Assert-ExitCode "Docker Compose"

$envFile = Join-Path $coffeeops ".env"

if (-not (Test-Path $envFile)) {
    $template = Get-Content "$coffeeops\.env.example" -Raw

    if (-not $template.Contains("GRAFANA_ADMIN_PASSWORD=CHANGE_ME")) {
        throw "Unexpected .env.example configuration"
    }

    $template = $template.Replace(
        "GRAFANA_ADMIN_PASSWORD=CHANGE_ME",
        "GRAFANA_ADMIN_PASSWORD=$(New-RandomHex)"
    )

    [System.IO.File]::WriteAllText(
        $envFile,
        $template,
        [System.Text.UTF8Encoding]::new($false)
    )
}

$tokenDirectory = Join-Path $env:LOCALAPPDATA "CoffeeOps\development"

New-Item -ItemType Directory `
    -Path $tokenDirectory -Force | Out-Null

$env:COFFEEOPS_TOKEN_FILE = Join-Path $tokenDirectory "operator.token"

if (-not (Test-Path $env:COFFEEOPS_TOKEN_FILE)) {
    [System.IO.File]::WriteAllText(
        $env:COFFEEOPS_TOKEN_FILE,
        (New-RandomHex),
        [System.Text.Encoding]::ASCII
    )
}

$token = (Get-Content -Raw $env:COFFEEOPS_TOKEN_FILE).Trim()

if ($token.Length -lt 32) {
    throw "Invalid operator token"
}

Remove-Variable token

$logDirectory = Join-Path $coffeeops "data\logs"

New-Item -ItemType Directory `
    -Path $logDirectory -Force | Out-Null

$logFile = Join-Path $logDirectory "sentinel-backend.jsonl"

if (-not (Test-Path $logFile)) {
    New-Item -ItemType File -Path $logFile | Out-Null
}

$cc = @(
    "-f", "$coffeeops\compose.yaml",
    "-f", "$coffeeops\compose.override.yaml",
    "-f", "$coffeeops\compose.api.yaml",
    "-f", "$coffeeops\compose.web.yaml"
)

$sc = @(
    "-f", "$sentinel\compose.yaml",
    "-f", "$sentinel\compose.coffeeops.yaml"
)

Push-Location $coffeeops

try {
    docker compose @cc config --quiet
    Assert-ExitCode "CoffeeOps configuration"

    docker compose @cc up -d --build --wait --wait-timeout 180
    Assert-ExitCode "CoffeeOps deployment"
}
finally {
    Pop-Location
}

Push-Location $sentinel

try {
    docker compose @sc config --quiet
    Assert-ExitCode "Sentinel configuration"

    docker compose @sc up -d --build --wait --wait-timeout 180
    Assert-ExitCode "Sentinel deployment"
}
finally {
    Pop-Location
}

$ready = Invoke-RestMethod `
    "http://127.0.0.1:8001/ready" -TimeoutSec 15

if ($ready.status -ne "ready") {
    throw "CoffeeOps is not ready"
}

$health = $null

for ($i = 0; $i -lt 30; $i++) {
    try {
        $health = Invoke-RestMethod `
            "http://127.0.0.1:8000/api/health" -TimeoutSec 5

        if ($health.mqtt) {
            break
        }
    }
    catch {
        Write-Host "Checking Sentinel availability..."
    }

    Start-Sleep -Seconds 2
}

if (-not $health.mqtt) {
    throw "Sentinel MQTT connection unavailable"
}

Write-Host ""
Write-Host "PASS: Both platforms operational" -ForegroundColor Green
Write-Host ""
Write-Host "CoffeeOps : http://127.0.0.1:5174"
Write-Host "Sentinel  : http://127.0.0.1:5173"
Write-Host "Grafana   : http://127.0.0.1:3000"
Write-Host "Simulator : http://127.0.0.1:5173/simulator"
Write-Host ""
Write-Host "Operator token file:"
Write-Host $env:COFFEEOPS_TOKEN_FILE
