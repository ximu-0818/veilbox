$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "[1/3] Generating VeilBox icon..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe build_icon.py

Write-Host "[2/3] Building frontend production bundle..." -ForegroundColor Cyan
Push-Location frontend
npm run build
Pop-Location

Write-Host "[3/3] Packaging standalone VeilBox.exe with PyInstaller..." -ForegroundColor Cyan
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean veilbox.spec

Write-Host ""
Write-Host "Build complete! Executable location:" -ForegroundColor Green
Write-Host "  $Root\dist\VeilBox\VeilBox.exe" -ForegroundColor Green
