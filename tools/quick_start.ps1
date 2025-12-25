# Quick-Start: Projekt-Chat Export
# Fuehrt Setup + Export automatisch durch

param(
    [switch]$SkipSetup
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Claude.ai Projekt-Chat Exporter - Quick Start" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Schritt 1: Setup
if (-not $SkipSetup) {
    Write-Host "[1/3] Playwright Setup..." -ForegroundColor Yellow
    Write-Host ""
    
    # Pruefe ob bereits installiert
    $playwrightInstalled = $false
    try {
        $null = python -c "import playwright" 2>&1
        if ($LASTEXITCODE -eq 0) {
            $playwrightInstalled = $true
            Write-Host "  OK Playwright bereits installiert" -ForegroundColor Green
        }
    } catch {
        # Nicht installiert
    }
    
    if (-not $playwrightInstalled) {
        Write-Host "  Installiere Playwright..." -ForegroundColor Yellow
        pip install playwright --quiet
        python -m playwright install chromium
        Write-Host "  OK Installation abgeschlossen" -ForegroundColor Green
    }
    
    Write-Host ""
}

# Schritt 2: Export durchfuehren
Write-Host "[2/3] Starte Projekt-Export..." -ForegroundColor Yellow
Write-Host ""
Write-Host "  WARNUNG: Browser oeffnet sich gleich" -ForegroundColor Yellow
Write-Host "  WARNUNG: Falls Login noetig: 90 Sekunden Zeit" -ForegroundColor Yellow
Write-Host ""

Start-Sleep -Seconds 2

python export_project_chats.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "FEHLER: Export fehlgeschlagen!" -ForegroundColor Red
    Write-Host "   Siehe Fehlermeldung oben" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}

# Schritt 3: Verifizierung
Write-Host ""
Write-Host "[3/3] Verifiziere Export..." -ForegroundColor Yellow

$archivePath = "project_chats.tar.gz"

if (Test-Path $archivePath) {
    $size = (Get-Item $archivePath).Length / 1MB
    Write-Host "  OK Archiv erstellt: $archivePath" -ForegroundColor Green
    Write-Host "  Groesse: $([math]::Round($size, 2)) MB" -ForegroundColor Gray
} else {
    Write-Host "  FEHLER: Archiv nicht gefunden!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  EXPORT ABGESCHLOSSEN" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""

Write-Host "Naechste Schritte:" -ForegroundColor Cyan
Write-Host "  1. Kopiere $archivePath nach E:\Building_Agent\data\chats\" -ForegroundColor White
Write-Host "  2. Entpacke: tar -xzf project_chats.tar.gz" -ForegroundColor White
Write-Host "  3. Integriere in BA Search-Tool" -ForegroundColor White
Write-Host ""

# Automatische Integration anbieten
$response = Read-Host "Soll ich das Archiv jetzt nach E:\Building_Agent\data\chats\ kopieren? (j/n)"

if ($response -eq 'j' -or $response -eq 'J') {
    $targetDir = "E:\Building_Agent\data\chats"
    
    if (-not (Test-Path $targetDir)) {
        New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
    }
    
    Copy-Item $archivePath "$targetDir\" -Force
    Write-Host "OK Archiv kopiert nach $targetDir\" -ForegroundColor Green
    
    # Entpacken anbieten
    $response2 = Read-Host "Jetzt entpacken? (j/n)"
    
    if ($response2 -eq 'j' -or $response2 -eq 'J') {
        Push-Location $targetDir
        tar -xzf project_chats.tar.gz
        Move-Item all_project_chats\* . -Force
        Remove-Item all_project_chats -Recurse -Force
        
        $mdCount = (Get-ChildItem *.md).Count
        Write-Host "OK $mdCount Chat-Dateien entpackt" -ForegroundColor Green
        
        Pop-Location
    }
}

Write-Host ""
Write-Host "Fertig!" -ForegroundColor Green
Write-Host ""
