# Bereinigung: Lösche leere Basis-Chats und stelle echte wieder her

$ErrorActionPreference = "Stop"

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Chat-History Bereinigung" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

$chatsDir = "E:\Building_Agent\data\chats"

# 1. Prüfe basis/ Dateien
Write-Host "[1/3] Prüfe basis/ Ordner..." -ForegroundColor Yellow

$basisFiles = Get-ChildItem "$chatsDir\basis\*.md"
$emptyCount = 0

foreach ($file in $basisFiles | Select-Object -First 10) {
    $content = Get-Content $file.FullName -Raw
    $hasMessages = ($content -match "\*\*You\*\*:" -or $content -match "\*\*Claude\*\*:")
    
    if (-not $hasMessages) {
        $emptyCount++
    }
}

if ($emptyCount -gt 5) {
    Write-Host "  PROBLEM: $emptyCount/10 Dateien sind leer!" -ForegroundColor Red
    Write-Host "  Das sind die alten fehlerhaften Projekt-Chats" -ForegroundColor Yellow
    
    $cleanup = Read-Host "`n  Leere Dateien löschen? (j/n)"
    
    if ($cleanup -eq 'j' -or $cleanup -eq 'J') {
        Write-Host "`n  Lösche leere Dateien..." -ForegroundColor Yellow
        Remove-Item "$chatsDir\basis\*.md" -Force
        Write-Host "  OK Gelöscht" -ForegroundColor Green
    }
} else {
    Write-Host "  OK Basis-Chats haben Messages" -ForegroundColor Green
}

# 2. Prüfe ob Backup existiert
Write-Host "`n[2/3] Suche echte Basis-Chats..." -ForegroundColor Yellow

$backupDirs = Get-ChildItem "$chatsDir*backup*" -Directory -ErrorAction SilentlyContinue

if ($backupDirs.Count -gt 0) {
    Write-Host "  Gefunden: $($backupDirs.Count) Backup-Ordner" -ForegroundColor Green
    
    foreach ($backup in $backupDirs) {
        $count = (Get-ChildItem "$($backup.FullName)\*.md" -ErrorAction SilentlyContinue).Count
        Write-Host "    - $($backup.Name): $count Dateien" -ForegroundColor Gray
    }
    
    $restore = Read-Host "`n  Aus Backup wiederherstellen? (j/n)"
    
    if ($restore -eq 'j' -or $restore -eq 'J') {
        $selectedBackup = $backupDirs[0]  # Neuestes Backup
        
        Write-Host "`n  Kopiere aus $($selectedBackup.Name)..." -ForegroundColor Yellow
        Copy-Item "$($selectedBackup.FullName)\*.md" "$chatsDir\basis\" -Force
        
        $newCount = (Get-ChildItem "$chatsDir\basis\*.md").Count
        Write-Host "  OK $newCount Dateien wiederhergestellt" -ForegroundColor Green
    }
} else {
    Write-Host "  Keine Backup-Ordner gefunden" -ForegroundColor Yellow
    Write-Host "`n  Alternative: claude_chats.tar.gz extrahieren" -ForegroundColor Yellow
    
    $tarFile = "E:\Building_Agent\data\chats\claude_chats.tar.gz"
    
    if (Test-Path $tarFile) {
        Write-Host "  Gefunden: claude_chats.tar.gz" -ForegroundColor Green
        
        $extract = Read-Host "`n  Extrahieren? (j/n)"
        
        if ($extract -eq 'j' -or $extract -eq 'J') {
            Write-Host "`n  Extrahiere..." -ForegroundColor Yellow
            
            # Temporäres Verzeichnis
            $tempDir = "$env:TEMP\basis_extract"
            if (Test-Path $tempDir) {
                Remove-Item $tempDir -Recurse -Force
            }
            New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
            
            # Extrahieren
            tar -xzf $tarFile -C $tempDir
            
            # Kopiere MD-Dateien
            $mdFiles = Get-ChildItem "$tempDir\*.md" -Recurse
            foreach ($file in $mdFiles) {
                Copy-Item $file.FullName "$chatsDir\basis\" -Force
            }
            
            # Cleanup
            Remove-Item $tempDir -Recurse -Force
            
            $newCount = (Get-ChildItem "$chatsDir\basis\*.md").Count
            Write-Host "  OK $newCount Dateien extrahiert" -ForegroundColor Green
        }
    } else {
        Write-Host "  claude_chats.tar.gz nicht gefunden" -ForegroundColor Red
    }
}

# 3. Finale Statistik
Write-Host "`n[3/3] Neue Statistik..." -ForegroundColor Yellow

$stats = @{}
foreach ($folder in @('basis', 'projekt_15', 'projekt_16')) {
    $path = Join-Path $chatsDir $folder
    if (Test-Path $path) {
        $count = (Get-ChildItem "$path\*.md" -ErrorAction SilentlyContinue).Count
        $stats[$folder] = $count
    }
}

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host "  Bereinigung abgeschlossen" -ForegroundColor Green
Write-Host "============================================================`n" -ForegroundColor Green

Write-Host "Verteilung:" -ForegroundColor Cyan
foreach ($folder in @('basis', 'projekt_15', 'projekt_16')) {
    if ($stats.ContainsKey($folder)) {
        Write-Host "  $folder`.PadRight(15) $($stats[$folder]) Chats" -ForegroundColor White
    }
}

$total = ($stats.Values | Measure-Object -Sum).Sum
Write-Host "`nGesamt: $total Chats" -ForegroundColor Cyan

Write-Host "`nNächster Schritt: Feature erneut testen" -ForegroundColor Yellow
Write-Host "  cd E:\Building_Agent\tools" -ForegroundColor White
Write-Host "  .\test_chat_search.ps1" -ForegroundColor White
Write-Host ""
