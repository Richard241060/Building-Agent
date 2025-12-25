# Test Chat History Search Feature V2
# Mit Unterordner-Unterstützung

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Chat History Search - Feature Test V2" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

# Test 1: Import
Write-Host "[Test 1] Feature Import..." -ForegroundColor Yellow
try {
    python -c "import sys; sys.path.insert(0, r'E:\Building_Agent'); from features.chat_history_search.src.chat_search_wrapper import ChatHistorySearchWrapper; print('OK')"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  OK Feature kann importiert werden" -ForegroundColor Green
    } else {
        Write-Host "  FEHLER beim Import" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "  FEHLER: $_" -ForegroundColor Red
    exit 1
}

# Test 2: Ordner-Struktur
Write-Host "`n[Test 2] Ordner-Struktur..." -ForegroundColor Yellow
$chatsDir = "E:\Building_Agent\data\chats"

foreach ($folder in @('basis', 'projekt_15', 'projekt_16')) {
    $path = Join-Path $chatsDir $folder
    
    if (Test-Path $path) {
        $count = (Get-ChildItem "$path\*.md" -ErrorAction SilentlyContinue).Count
        Write-Host "  OK $folder`.PadRight(15) - $count Dateien" -ForegroundColor Green
    } else {
        Write-Host "  - $folder`.PadRight(15) - nicht vorhanden" -ForegroundColor Gray
    }
}

# Test 3: Funktions-Test
Write-Host "`n[Test 3] Funktions-Tests..." -ForegroundColor Yellow

$testScript = @"
import sys
sys.path.insert(0, r'E:\Building_Agent')

from features.chat_history_search.src.chat_search_tools import (
    search_chats, 
    list_recent_chats,
    get_statistics
)

print('='*60)
print('Test: get_statistics')
print('='*60)
result = get_statistics()
print(result)

print('\n' + '='*60)
print('Test: list_recent_chats(5)')
print('='*60)
result = list_recent_chats(limit=5)
print(result[:500])

print('\n' + '='*60)
print('Test: search_chats("Memory")')
print('='*60)
result = search_chats('Memory', max_results=2)
print(result[:800])
"@

$testScript | Out-File -FilePath "test_chat_v2.py" -Encoding UTF8

python test_chat_v2.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n  OK Alle Funktions-Tests erfolgreich" -ForegroundColor Green
} else {
    Write-Host "`n  FEHLER bei Funktions-Tests" -ForegroundColor Red
}

# Cleanup
Remove-Item test_chat_v2.py -ErrorAction SilentlyContinue

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Feature-Test abgeschlossen" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

Write-Host "Nächster Schritt: BA Integration" -ForegroundColor Yellow
Write-Host "  - Feature ist bereit für BA" -ForegroundColor White
Write-Host "  - Tools: search_chats, get_chat_by_filename, list_recent_chats, get_statistics" -ForegroundColor White
Write-Host ""
