# Launch N3 ROOT (redesigned copy) with a Python 3.12 env, elevated.
# Prefers the repo-local .venv312; falls back to the sibling original checkout's env
# so this copy stays runnable without duplicating a 660 MB environment.
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

$py = Join-Path $root ".venv312\python.exe"
if (-not (Test-Path $py)) {
    $sibling = Join-Path (Split-Path $root -Parent) "DJI-GOGGLE-N3-ADB-ROOT-SHELL-APP\.venv312\python.exe"
    if (Test-Path $sibling) { $py = $sibling }
}

if (-not (Test-Path $py)) {
    Write-Host "Python env missing: $py" -ForegroundColor Red
    Write-Host "Run: python -m venv .venv312 && .venv312\Scripts\python.exe -m pip install -r requirements.txt"
    exit 1
}

$elevated = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)

if ($elevated) {
    Set-Location $root
    & $py "app\webapp.py"
} else {
    Start-Process -FilePath $py -ArgumentList "app\webapp.py" -WorkingDirectory $root -Verb RunAs
}
