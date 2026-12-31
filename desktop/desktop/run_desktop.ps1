$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw "Project virtual environment not found at .venv. Create it and install desktop\requirements.txt first."
}
Set-Location $PSScriptRoot
& $Python main.py @args
