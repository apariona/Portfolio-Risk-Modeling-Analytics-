# Start Black Swan on this computer. Nothing is hosted and nothing costs money.
# Usage (from the black-swan folder):  powershell -ExecutionPolicy Bypass -File .\start-blackswan.ps1
# Stop it with Ctrl+C in this window. Optional: -Port 8601 if 8600 is already in use.
# Runs the illustrative synthetic market by default (no market data is used). -RealData uses your local copy of
# the French archive instead (local only; it is downloaded to data/ on first use and never redistributed).
param([int]$Port = 8600, [switch]$RealData)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "First run: creating the Python environment..."
    py -3.12 -m venv .venv
    & $py -m pip install -r requirements-app.txt
}

if (-not (Test-Path "web\dist\index.html")) {
    Write-Host "First run: building the interface (needs Node.js LTS)..."
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { $env:Path += ";C:\Program Files\nodejs" }
    Push-Location web
    npm install
    npm run build
    Pop-Location
}

$env:BLACKSWAN_DATA = $(if ($RealData) { "real" } else { "synthetic" })
Write-Host "Black Swan ($env:BLACKSWAN_DATA data): http://localhost:$Port  (Ctrl+C to stop)"
Start-Job -ScriptBlock { Start-Sleep -Seconds 4; Start-Process "http://localhost:$using:Port" } | Out-Null
& $py -m uvicorn api.main:app --host 127.0.0.1 --port $Port
