# One-click launcher for the Fawri Download Portal (http://127.0.0.1:8800)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$LocalVenvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$AgentVenvPy = Join-Path (Split-Path $PSScriptRoot -Parent) "local-agent\.venv\Scripts\python.exe"

if (Test-Path $LocalVenvPy) {
    $Py = $LocalVenvPy
} elseif (Test-Path $AgentVenvPy) {
    $Py = $AgentVenvPy
} else {
    $Py = "python"
}

Write-Host "Starting Fawri Download Website on http://127.0.0.1:8800 ..."
Start-Process "http://127.0.0.1:8800"
& $Py -m uvicorn server:app --host 127.0.0.1 --port 8800
