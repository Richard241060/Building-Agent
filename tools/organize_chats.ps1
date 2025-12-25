# Chat-History Organisation
# Strukturiert Chats in Unterordner

$ErrorActionPreference = "Stop"

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Chat-History Organisation" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

$chatsDir = "E:\Building_Agent\data\chats"

# 1. Struktur erstellen
Write-Host "[1/4] Erstelle Ordnerstruktur..." -ForegroundColor Yellow

$folders = @{
    'basis'      = 'Basis-Chats (offizieller Export, DE/EN, ohne Spanisch)'
    'projekt_15' = 'Projekt: Programmier-Agent'
    'projekt_16' = 'Projekt: Progammierende, lokale KI'
}

foreach ($folder in $folders.Keys) {
    $path = Join-Path $chatsDir $folder
    if (-not (Test-Path $path)) {
        New-Item -ItemType Directory -Path $path -Force | Out-Null
        Write-Host "      Erstellt: $folder" -ForegroundColor Green
    } else {
        Write-Host "      Existiert: $folder" -ForegroundColor Gray
    }
}

# 2. Bestehende Dateien nach basis/ verschieben
Write-Host "`n[2/4] Verschiebe bestehende Chats nach basis/..." -ForegroundColor Yellow

$existingFiles = Get-ChildItem "$chatsDir\*.md" -ErrorAction SilentlyContinue

if ($existingFiles.Count -gt 0) {
    Write-Host "      $($existingFiles.Count) Dateien gefunden" -ForegroundColor Gray
    
    foreach ($file in $existingFiles) {
        Move-Item $file.FullName "$chatsDir\basis\" -Force
    }
    
    Write-Host "      OK nach basis/ verschoben" -ForegroundColor Green
} else {
    Write-Host "      Keine Dateien im Root" -ForegroundColor Gray
}

# 3. Downloads nach projekt_16/ verschieben
Write-Host "`n[3/4] Verschiebe Downloads nach projekt_16/..." -ForegroundColor Yellow

$downloadPath = "$env:USERPROFILE\Downloads"
$newFiles = Get-ChildItem "$downloadPath\claude*.md" -ErrorAction SilentlyContinue

if ($newFiles.Count -gt 0) {
    Write-Host "      $($newFiles.Count) neue Dateien in Downloads" -ForegroundColor Gray
    
    # Teste erste Datei
    $testFile = $newFiles[0]
    $content = Get-Content $testFile.FullName -Raw
    
    $hasMessages = ($content -match "---\s*\*\*You\*\*:" -or $content -match "---\s*\*\*Claude\*\*:")
    
    if ($hasMessages) {
        Write-Host "      Test: Messages vorhanden ✓" -ForegroundColor Green
    } else {
        Write-Host "      WARNUNG: Keine Messages erkannt!" -ForegroundColor Yellow
    }
    
    foreach ($file in $newFiles) {
        Move-Item $file.FullName "$chatsDir\projekt_16\" -Force
    }
    
    Write-Host "      OK nach projekt_16/ verschoben" -ForegroundColor Green
} else {
    Write-Host "      Keine neuen Dateien in Downloads" -ForegroundColor Gray
}

# 4. Statistik
Write-Host "`n[4/4] Erstelle Statistik..." -ForegroundColor Yellow

$stats = @{}
foreach ($folder in $folders.Keys) {
    $path = Join-Path $chatsDir $folder
    $count = (Get-ChildItem "$path\*.md" -ErrorAction SilentlyContinue).Count
    $stats[$folder] = $count
}

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host "  Organisation abgeschlossen!" -ForegroundColor Green
Write-Host "============================================================`n" -ForegroundColor Green

Write-Host "Verteilung:" -ForegroundColor Cyan
foreach ($folder in $folders.Keys) {
    $desc = $folders[$folder]
    $count = $stats[$folder]
    Write-Host "  [$count Chats]".PadRight(15) -NoNewline -ForegroundColor White
    Write-Host "$folder" -ForegroundColor Yellow
    Write-Host "            $desc" -ForegroundColor Gray
}

$total = ($stats.Values | Measure-Object -Sum).Sum
Write-Host "`nGesamt: $total Chats" -ForegroundColor Cyan
Write-Host "Ort: $chatsDir" -ForegroundColor Gray

Write-Host "`nStruktur:" -ForegroundColor Yellow
Write-Host "  chats\" -ForegroundColor White
Write-Host "  ├── basis\          ($($stats['basis']) Dateien)" -ForegroundColor Gray
Write-Host "  ├── projekt_15\     ($($stats['projekt_15']) Dateien)" -ForegroundColor Gray
Write-Host "  └── projekt_16\     ($($stats['projekt_16']) Dateien)" -ForegroundColor Gray

Write-Host "`nNächster Schritt:" -ForegroundColor Yellow
Write-Host "  - Projekt #15 auch exportieren? → Weitere ~200 Chats" -ForegroundColor White
Write-Host "  - Oder jetzt testen? → cd E:\Building_Agent\tools && .\check_messages.ps1" -ForegroundColor White
Write-Host ""
