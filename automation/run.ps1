$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q -r requirements-dev.txt
.\.venv\Scripts\python.exe -m src.cli sample --out output
.\.venv\Scripts\python.exe -m pytest
Write-Host 'OK: aged-care-digital-readiness-assessment'
