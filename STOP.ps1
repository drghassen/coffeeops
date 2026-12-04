$ErrorActionPreference = "Stop"

$coffeeops = $PSScriptRoot
$sentinel = Join-Path (Split-Path $coffeeops -Parent) "explorer_sentinel"

$env:COFFEEOPS_TOKEN_FILE = Join-Path `
    $env:LOCALAPPDATA `
    "CoffeeOps\development\operator.token"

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

Push-Location $sentinel

try {
    docker compose @sc stop

    if ($LASTEXITCODE -ne 0) {
        throw "FAIL: Sentinel shutdown"
    }
}
finally {
    Pop-Location
}

Push-Location $coffeeops

try {
    docker compose @cc stop

    if ($LASTEXITCODE -ne 0) {
        throw "FAIL: CoffeeOps shutdown"
    }
}
finally {
    Pop-Location
}

Write-Host "PASS: Platforms stopped. Data preserved." `
    -ForegroundColor Green
