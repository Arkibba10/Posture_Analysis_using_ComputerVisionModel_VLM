# Run the backend API tests. They force replay mode and a temporary answers CSV,
# so they never touch work/form_model, the rating key, or real evaluation data.
#
#   ./scripts/test-backend.ps1
#   ./scripts/test-backend.ps1 -PythonPath <path>

[CmdletBinding()]
param(
    [string]$PythonPath = 'python'
)

$ErrorActionPreference = 'Stop'
$webapp = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $webapp 'backend'

Push-Location $backend
try {
    & $PythonPath -m pytest -q
} finally {
    Pop-Location
}
