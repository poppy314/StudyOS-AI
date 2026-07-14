param(
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "Create the project virtual environment before building the release."
}

$Python = ".venv\Scripts\python.exe"
& $Python -m pip install -r requirements.txt
if (-not $SkipTests) {
    $env:QT_QPA_PLATFORM = "offscreen"
    & $Python -m pytest -q
}
& $Python -m PyInstaller --noconfirm --clean `
    --name "StudyOS-AI" `
    --windowed `
    --collect-all "PyQt6" `
    "main.py"

Write-Host "Release executable: $ProjectRoot\dist\StudyOS-AI\StudyOS-AI.exe"
