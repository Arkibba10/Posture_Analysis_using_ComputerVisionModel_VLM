# Start the FORMA review service.
#
#   ./scripts/run-backend.ps1                     # replay mode on 127.0.0.1:8000
#   ./scripts/run-backend.ps1 -Mode real          # GPU host
#   ./scripts/run-backend.ps1 -PythonPath <path>  # specific interpreter/venv
#
# Replay mode ignores and deletes uploads, returning a recorded session. Real
# mode shells out to code/live_pipeline.py and needs a GPU worker.

[CmdletBinding()]
param(
    [ValidateSet('replay', 'real')]
    [string]$Mode = 'replay',
    [string]$PythonPath = 'python',
    [string]$HostAddress = '127.0.0.1',
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
$webapp = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $webapp 'backend'

$env:AGON_MODE = $Mode
Write-Host "FORMA review service -> http://${HostAddress}:${Port}  (mode: $Mode)"

Push-Location $backend
try {
    & $PythonPath -m uvicorn app.main:app --host $HostAddress --port $Port
} finally {
    Pop-Location
}
