# Run the Vite dev server. The backend must already be running (its /api routes
# are proxied). Open http://127.0.0.1:5173.
#
#   ./scripts/run-frontend.ps1
#   ./scripts/run-frontend.ps1 -ApiTarget http://127.0.0.1:8000

[CmdletBinding()]
param(
    [string]$ApiTarget = 'http://127.0.0.1:8000',
    [string]$Npm = 'npm.cmd',
    [switch]$Install
)

$ErrorActionPreference = 'Stop'
$webapp = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $webapp 'frontend'

Push-Location $frontend
try {
    if ($Install -or -not (Test-Path (Join-Path $frontend 'node_modules'))) {
        Write-Host 'Installing front-end dependencies...'
        & $Npm install --no-audit --no-fund
    }
    $env:VITE_API_TARGET = $ApiTarget
    Write-Host "Vite dev server -> http://127.0.0.1:5173  (API: $ApiTarget)"
    & $Npm run dev
} finally {
    Pop-Location
}
