# Arbitaj Bot - Guncelleme paketi olusturucu (CIHAD icin)
# ============================================================
# Kullanim:
#   1) VERSION dosyasindaki surumu yukselt (orn. 1.0.8 -> 1.0.9)
#   2) Bu scripti calistir:
#        powershell -ExecutionPolicy Bypass -File .\build-update.ps1 -GitHubUser "KULLANICIN" -Repo "arbitaj-bot"
#   3) 'guncelleme' klasorundeki 2 dosyayi GitHub Release'e yukle:
#        - version.json
#        - arbitaj-update.zip
#
# Musteri botu bu version.json'u okuyup otomatik gunceller.
# ============================================================

param(
    [string]$GitHubUser = "KULLANICI_ADIN",
    [string]$Repo = "arbitaj-bot",
    [string]$Notes = ""
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$ver = (Get-Content "$root\VERSION" -Raw).Trim()
$outDir = "$root\guncelleme"
$zipPath = "$outDir\arbitaj-update.zip"
$jsonPath = "$outDir\version.json"

Write-Host "=== Guncelleme paketi olusturuluyor (v$ver) ===" -ForegroundColor Cyan

if (Test-Path $outDir) { Remove-Item -Recurse -Force $outDir }
New-Item -ItemType Directory -Path $outDir | Out-Null

# Pakete girecek dosyalar (KOD - .python HARIC, cunku gomulu Python degismez)
$staging = "$env:TEMP\arbitaj-update-build"
if (Test-Path $staging) { Remove-Item -Recurse -Force $staging }
New-Item -ItemType Directory -Path $staging | Out-Null

# src/ klasoru (pycache haric)
Copy-Item "$root\src" "$staging\src" -Recurse
Get-ChildItem "$staging\src" -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem "$staging\src" -Recurse -File -Filter "*.pyc" | Remove-Item -Force -ErrorAction SilentlyContinue

# Kok dosyalar
@("main.py","_post_install.py","start-bot.bat","stop-bot.bat","config.example.yaml",
  "KULLANIM-REHBERI.html","README-MUSTERI.txt","antivirus-istisna-ekle.bat","VERSION") | ForEach-Object {
    if (Test-Path "$root\$_") { Copy-Item "$root\$_" "$staging\$_" }
}

# Zip'le
Compress-Archive -Path "$staging\*" -DestinationPath $zipPath -Force
Remove-Item -Recurse -Force $staging
$zipSize = [Math]::Round((Get-Item $zipPath).Length / 1KB, 1)
Write-Host "  arbitaj-update.zip olusturuldu ($zipSize KB)" -ForegroundColor Green

# version.json
$downloadUrl = "https://github.com/$GitHubUser/$Repo/releases/latest/download/arbitaj-update.zip"
$json = [ordered]@{
    version = $ver
    url     = $downloadUrl
    notes   = $Notes
} | ConvertTo-Json
[System.IO.File]::WriteAllText($jsonPath, $json, [System.Text.UTF8Encoding]::new($false))
Write-Host "  version.json olusturuldu" -ForegroundColor Green

Write-Host ""
Write-Host "=== TAMAM ===" -ForegroundColor Cyan
Write-Host "Yuklenecek dosyalar ($outDir):" -ForegroundColor Yellow
Write-Host "  - version.json"
Write-Host "  - arbitaj-update.zip"
Write-Host ""
Write-Host "version.json icerigi:"
Write-Host $json -ForegroundColor Gray
Write-Host ""
Write-Host "Musteri config'inde olmasi gereken check_url:" -ForegroundColor Yellow
Write-Host "  https://github.com/$GitHubUser/$Repo/releases/latest/download/version.json" -ForegroundColor Cyan
