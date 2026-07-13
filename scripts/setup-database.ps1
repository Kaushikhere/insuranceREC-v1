# Database setup helper

Write-Host ""
Write-Host "=== Insurance Platform - Database Setup ===" -ForegroundColor Cyan

if (Test-Path "venv\Scripts\Activate.ps1") {
    & "venv\Scripts\Activate.ps1"
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}

Write-Host ""
Write-Host "Step 1: Testing database connection..." -ForegroundColor Yellow
$env:PYTHONPATH = (Get-Location).Path
python scripts/check_db.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "Connection failed. Check DATABASE_URL in .env" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 2: Creating tables..." -ForegroundColor Yellow
alembic upgrade head

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "SUCCESS! Tables created." -ForegroundColor Green
    Write-Host "Next: uvicorn app.main:app --reload" -ForegroundColor Cyan
}
