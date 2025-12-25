# Fix all imports in P2.5 files
# Replace "from ba_api." with direct imports

$ErrorActionPreference = "Continue"

Write-Host "Fixing imports in P2.5 files..." -ForegroundColor Yellow
Write-Host ""

$baseDir = "E:\Building_Agent\ba_api"
Set-Location $baseDir

$replacements = @(
    @{Pattern = "from ba_api\.core\."; Replace = "from core."}
    @{Pattern = "from ba_api\.database\."; Replace = "from database."}
    @{Pattern = "from ba_api\.services\."; Replace = "from services."}
    @{Pattern = "from ba_api\.utils\."; Replace = "from utils."}
    @{Pattern = "from ba_api\.api\."; Replace = "from api."}
    @{Pattern = "import ba_api\."; Replace = "import "}
)

$directories = @(
    "services",
    "utils",
    "api\schemas",
    "api\routes",
    "api"
)

$filesFixed = 0

foreach ($dir in $directories) {
    $fullPath = Join-Path $baseDir $dir
    if (Test-Path $fullPath) {
        $pyFiles = Get-ChildItem -Path $fullPath -Filter "*.py" -File
        
        foreach ($file in $pyFiles) {
            $content = Get-Content $file.FullName -Raw -Encoding UTF8
            $originalContent = $content
            
            foreach ($rep in $replacements) {
                $content = $content -replace $rep.Pattern, $rep.Replace
            }
            
            if ($content -ne $originalContent) {
                Set-Content -Path $file.FullName -Value $content -Encoding UTF8 -NoNewline
                Write-Host "  ✓ Fixed: $($file.Name)" -ForegroundColor Green
                $filesFixed++
            }
        }
    }
}

Write-Host ""
Write-Host "Fixed $filesFixed files" -ForegroundColor Cyan
Write-Host ""
