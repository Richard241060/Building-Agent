# P2.5 Integration Script
# Kopiert alle neuen P2.5 Dateien in die bestehende ba_api Struktur

$ErrorActionPreference = "Stop"

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "P2.5 INTEGRATION - AUTOMATISCH" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""

$baseDir = "E:\Building_Agent\ba_api"
$sourceDir = "$baseDir\p2_5_api_key_management\ba_api"

# Check if source exists
if (-not (Test-Path $sourceDir)) {
    Write-Host "ERROR: Source directory not found: $sourceDir" -ForegroundColor Red
    pause
    exit 1
}

Set-Location $baseDir

# Create backup
Write-Host "[BACKUP] Creating backup..." -ForegroundColor Yellow
$backupDir = ".backup_before_p2_5"
if (Test-Path $backupDir) {
    Remove-Item $backupDir -Recurse -Force
}
New-Item -ItemType Directory -Path $backupDir | Out-Null

# Backup important files
$filesToBackup = @("main.py", "requirements.txt", ".env.example")
foreach ($file in $filesToBackup) {
    if (Test-Path $file) {
        Copy-Item $file -Destination "$backupDir\$file"
        Write-Host "  ✓ Backed up: $file" -ForegroundColor Green
    }
}

# Backup api directory
if (Test-Path "api") {
    Copy-Item "api" -Destination "$backupDir\api" -Recurse
    Write-Host "  ✓ Backed up: api\" -ForegroundColor Green
}

Write-Host ""
Write-Host "[COPY] Copying NEW directories..." -ForegroundColor Yellow

# Copy new directories
$newDirs = @("core", "database", "services", "utils")
foreach ($dir in $newDirs) {
    $src = "$sourceDir\$dir"
    $dst = $dir
    
    if (Test-Path $src) {
        if (Test-Path $dst) {
            Remove-Item $dst -Recurse -Force
        }
        Copy-Item $src -Destination $dst -Recurse
        Write-Host "  ✓ Copied: $dir\" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "[COPY] Copying NEW api/ subdirectories..." -ForegroundColor Yellow

# Copy api subdirectories
$apiDirs = @("schemas", "routes")
foreach ($dir in $apiDirs) {
    $src = "$sourceDir\api\$dir"
    $dst = "api\$dir"
    
    if (Test-Path $src) {
        if (Test-Path $dst) {
            Remove-Item $dst -Recurse -Force
        }
        Copy-Item $src -Destination $dst -Recurse
        Write-Host "  ✓ Copied: api\$dir\" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "[COPY] Copying NEW api/ files..." -ForegroundColor Yellow

# Copy new api files
Copy-Item "$sourceDir\api\dependencies.py" -Destination "api\dependencies.py"
Write-Host "  ✓ Copied: api\dependencies.py" -ForegroundColor Green

Write-Host ""
Write-Host "[COPY] Copying NEW test files..." -ForegroundColor Yellow

# Copy test files
$testFiles = @(
    "test_key_management.py",
    "test_rate_limiting.py",
    "test_usage_tracking.py",
    "test_admin_auth.py",
    "conftest.py"
)
foreach ($file in $testFiles) {
    Copy-Item "$sourceDir\tests\$file" -Destination "tests\$file"
    Write-Host "  ✓ Copied: tests\$file" -ForegroundColor Green
}

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "✅ PHASE 1 COMPLETE!" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Copied:" -ForegroundColor Yellow
Write-Host "  • core/ (NEW)" -ForegroundColor White
Write-Host "  • database/ (NEW)" -ForegroundColor White
Write-Host "  • services/ (NEW)" -ForegroundColor White
Write-Host "  • utils/ (NEW)" -ForegroundColor White
Write-Host "  • api/schemas/ (NEW)" -ForegroundColor White
Write-Host "  • api/routes/ (NEW)" -ForegroundColor White
Write-Host "  • api/dependencies.py (NEW)" -ForegroundColor White
Write-Host "  • 5 new test files" -ForegroundColor White
Write-Host ""
Write-Host "Backup: $backupDir\" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next: Phase 2 - Updating existing files (config, auth, etc.)" -ForegroundColor Yellow
Write-Host ""
pause
