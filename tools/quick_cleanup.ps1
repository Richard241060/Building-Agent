# Schnelle Bereinigung - Nur Projekt_16 behalten

$chatsDir = "E:\Building_Agent\data\chats"

Write-Host "`nBereinige Chat-Ordner..." -ForegroundColor Yellow

# Lösche basis/ (leer/irrelevant)
if (Test-Path "$chatsDir\basis") {
    Remove-Item "$chatsDir\basis" -Recurse -Force
    Write-Host "  OK basis/ gelöscht (waren leer)" -ForegroundColor Green
}

# Lösche projekt_15/ (noch nicht exportiert)
if (Test-Path "$chatsDir\projekt_15") {
    Remove-Item "$chatsDir\projekt_15" -Recurse -Force
    Write-Host "  OK projekt_15/ gelöscht (leer)" -ForegroundColor Green
}

# Statistik
$count = (Get-ChildItem "$chatsDir\projekt_16\*.md").Count
Write-Host "`nFertig!" -ForegroundColor Green
Write-Host "  Projekt_16: $count Chats" -ForegroundColor Cyan
Write-Host "`nNächster Schritt: Feature testen" -ForegroundColor Yellow
Write-Host "  cd E:\Building_Agent\tools && .\test_chat_search.ps1" -ForegroundColor White
