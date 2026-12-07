$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root\backend"
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest -q
Set-Location "$root\frontend"
npm install
npm run build
Set-Location "$root\backend"
.\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000
