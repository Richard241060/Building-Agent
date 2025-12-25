# Playwright Setup für Projekt-Chat Export
# Einmalig ausführen vor dem ersten Export

Write-Host "Playwright Setup für Claude.ai Chat Export" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Python-Version prüfen
Write-Host "Prüfe Python-Installation..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python nicht gefunden!" -ForegroundColor Red
    Write-Host "   Bitte Python 3.10+ installieren" -ForegroundColor Yellow
    exit 1
}

# Playwright installieren
Write-Host "`nInstalliere Playwright Python-Paket..." -ForegroundColor Yellow
pip install playwright --quiet

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Installation fehlgeschlagen!" -ForegroundColor Red
    exit 1
}

# Browser-Binaries installieren
Write-Host "`nInstalliere Chromium-Browser..." -ForegroundColor Yellow
Write-Host "(Das dauert ~2-3 Minuten, Download ~120 MB)" -ForegroundColor Gray

python -m playwright install chromium

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Browser-Installation fehlgeschlagen!" -ForegroundColor Red
    exit 1
}

Write-Host "`n✅ Setup abgeschlossen!" -ForegroundColor Green
Write-Host "`nDu kannst jetzt den Export starten:" -ForegroundColor Cyan
Write-Host "   python export_project_chats.py" -ForegroundColor White
Write-Host ""
