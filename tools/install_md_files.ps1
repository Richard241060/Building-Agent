# Installation einzelner MD-Dateien aus Downloads
# Für Claude Exporter ohne ZIP

$ErrorActionPreference = "Stop"

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Projekt-Chat Installation (MD-Dateien)" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

# Finde MD-Dateien in Downloads
$downloadsPath = "$env:USERPROFILE\Downloads"
$mdFiles = Get-ChildItem "$downloadsPath\*.md" -ErrorAction SilentlyContinue | 
           Where-Object { $_.LastWriteTime -gt (Get-Date).AddHours(-2) } |  # Nur letzte 2 Stunden
           Sort-Object LastWriteTime -Descending

if ($mdFiles.Count -eq 0) {
    Write-Host "FEHLER: Keine MD-Dateien in Downloads gefunden (letzte 2 Stunden)" -ForegroundColor Red
    Write-Host "`nAlternativ: Manuell alle MD-Dateien aus Downloads nach" -ForegroundColor Yellow
    Write-Host "E:\Building_Agent\data\chats\ kopieren" -ForegroundColor Yellow
    exit 1
}

Write-Host "Gefunden: $($mdFiles.Count) MD-Dateien in Downloads" -ForegroundColor Green
Write-Host "Neueste: $($mdFiles[0].Name)" -ForegroundColor Gray
Write-Host "Älteste: $($mdFiles[-1].Name)" -ForegroundColor Gray

# Test erste Datei
Write-Host "`n[1/3] Prüfe ob Messages vorhanden..." -ForegroundColor Yellow
$testFile = $mdFiles[0]
$content = Get-Content $testFile.FullName -Raw

$userMsgs = ($content | Select-String "## 👤" -AllMatches).Matches.Count
$claudeMsgs = ($content | Select-String "## 🤖" -AllMatches).Matches.Count

Write-Host "      Test: $($testFile.Name)" -ForegroundColor Gray
Write-Host "      User: $userMsgs | Claude: $claudeMsgs" -ForegroundColor Gray

if ($userMsgs -eq 0 -and $claudeMsgs -eq 0) {
    Write-Host "`n      WARNUNG: Keine Messages!" -ForegroundColor Red
    $continue = Read-Host "      Trotzdem installieren? (j/n)"
    if ($continue -ne 'j') { exit 0 }
} else {
    Write-Host "      OK Messages vorhanden!" -ForegroundColor Green
}

# Ziel
$targetDir = "E:\Building_Agent\data\chats"

Write-Host "`n[2/3] Kopiere Dateien nach $targetDir..." -ForegroundColor Yellow

if (-not (Test-Path $targetDir)) {
    New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
}

$copiedCount = 0
foreach ($file in $mdFiles) {
    Copy-Item $file.FullName "$targetDir\" -Force
    $copiedCount++
    
    if ($copiedCount % 50 -eq 0) {
        Write-Host "      $copiedCount / $($mdFiles.Count)..." -ForegroundColor Gray
    }
}

Write-Host "      OK $copiedCount Dateien kopiert" -ForegroundColor Green

# Optional: Löschen aus Downloads
Write-Host "`n[3/3] Aufräumen..." -ForegroundColor Yellow
$cleanup = Read-Host "      MD-Dateien aus Downloads löschen? (j/n)"

if ($cleanup -eq 'j' -or $cleanup -eq 'J') {
    foreach ($file in $mdFiles) {
        Remove-Item $file.FullName -Force
    }
    Write-Host "      OK Downloads bereinigt" -ForegroundColor Green
} else {
    Write-Host "      Downloads behalten" -ForegroundColor Gray
}

# Statistik
Write-Host "`n============================================================" -ForegroundColor Green
Write-Host "  Installation abgeschlossen!" -ForegroundColor Green
Write-Host "============================================================`n" -ForegroundColor Green

$finalCount = (Get-ChildItem "$targetDir\*.md").Count
Write-Host "Gesamt: $finalCount Chat-Dateien" -ForegroundColor Cyan
Write-Host "Ort: $targetDir" -ForegroundColor Gray

Write-Host "`nNächster Schritt: Testen" -ForegroundColor Yellow
Write-Host "  cd E:\Building_Agent\tools" -ForegroundColor White
Write-Host "  .\check_messages.ps1" -ForegroundColor White
Write-Host ""
