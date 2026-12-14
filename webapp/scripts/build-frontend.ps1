# Build the production bundle into frontend/dist, which the backend serves.
#
#   ./scripts/build-frontend.ps1

[CmdletBinding()]
param(
    [string]$Npm = 'npm.cmd'
)

$ErrorActionPreference = 'Stop'
$webapp = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $webapp 'frontend'

Push-Location $frontend
try {
    if (-not (Test-Path (Join-Path $frontend 'node_modules'))) {
        Write-Host 'Installing front-end dependencies...'
        & $Npm install --no-audit --no-fund
    }
    & $Npm run build
} finally {
    Pop-Location
}
