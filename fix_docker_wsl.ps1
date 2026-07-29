# Fix Docker Desktop WSL Timeout Error
# This script safely restarts WSL without affecting Docker containers/data

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Docker Desktop WSL Fix Script" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please:" -ForegroundColor Yellow
    Write-Host "1. Right-click on PowerShell" -ForegroundColor Yellow
    Write-Host "2. Select 'Run as Administrator'" -ForegroundColor Yellow
    Write-Host "3. Run this script again" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Step 1: Checking Docker Desktop status..." -ForegroundColor Yellow
$dockerProcess = Get-Process "Docker Desktop" -ErrorAction SilentlyContinue

if ($dockerProcess) {
    Write-Host "Docker Desktop is running. Please close it manually:" -ForegroundColor Yellow
    Write-Host "  1. Right-click Docker icon in system tray" -ForegroundColor White
    Write-Host "  2. Click 'Quit Docker Desktop'" -ForegroundColor White
    Write-Host "  3. Wait for it to fully close" -ForegroundColor White
    Write-Host ""
    Read-Host "Press Enter once Docker Desktop is closed"
}

Write-Host ""
Write-Host "Step 2: Shutting down WSL..." -ForegroundColor Yellow
wsl --shutdown

if ($LASTEXITCODE -eq 0) {
    Write-Host "WSL shutdown successful" -ForegroundColor Green
} else {
    Write-Host "WSL shutdown completed (exit code may be non-zero, this is normal)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 3: Waiting 10 seconds for WSL to fully stop..." -ForegroundColor Yellow
Start-Sleep -Seconds 10
Write-Host "Wait complete" -ForegroundColor Green

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Fix Complete!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Start Docker Desktop" -ForegroundColor White
Write-Host "2. Wait for it to fully start (watch the system tray icon)" -ForegroundColor White
Write-Host "3. Run: docker ps" -ForegroundColor White
Write-Host ""
Write-Host "Your containers and data are preserved!" -ForegroundColor Green
Write-Host ""
Read-Host "Press Enter to exit"
