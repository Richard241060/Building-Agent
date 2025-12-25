# Teste ob Messages in exportierten Dateien sind

$testFile = Get-ChildItem "E:\Building_Agent\data\chats\2025-*.md" | Select-Object -First 1

Write-Host "Teste Datei: $($testFile.Name)" -ForegroundColor Yellow
Write-Host ""

$content = Get-Content $testFile.FullName -Raw

# Zähle Zeilen
$lines = $content -split "`n"
Write-Host "Zeilen gesamt: $($lines.Count)" -ForegroundColor Cyan

# Suche nach Message-Markern
$userMessages = ($content | Select-String "## 👤 User" -AllMatches).Matches.Count
$claudeMessages = ($content | Select-String "## 🤖 Claude" -AllMatches).Matches.Count

Write-Host "User Messages: $userMessages" -ForegroundColor Green
Write-Host "Claude Messages: $claudeMessages" -ForegroundColor Green

# Zeige ersten Teil
Write-Host "`nErste 50 Zeilen:" -ForegroundColor Yellow
$lines[0..49] -join "`n"

if ($userMessages -eq 0 -and $claudeMessages -eq 0) {
    Write-Host "`n❌ PROBLEM: Keine Messages in Datei!" -ForegroundColor Red
} else {
    Write-Host "`n✅ OK: Messages gefunden!" -ForegroundColor Green
}
