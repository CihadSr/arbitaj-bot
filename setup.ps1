# Arbitaj Bot - Kurulum yardimci betigi
# Kullanim:
#   PowerShell'i bu dizinde ac, sunu calistir:
#     powershell -ExecutionPolicy Bypass -File .\setup.ps1

$ErrorActionPreference = "Stop"

function Section($n, $total, $title) {
    Write-Host ""
    Write-Host "[$n/$total] $title" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Arbitaj Bot - Kurulum"                          -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan

# ----- 1. Python kontrolu -----
Section 1 4 "Python kontrolu"
$pyOk = $false
$verLine = ""
try {
    $verLine = (& python --version 2>&1) -join " "
    if ($verLine -match "Python 3\.(\d+)") {
        $minor = [int]$Matches[1]
        if ($minor -ge 9) {
            Write-Host "      OK: $verLine" -ForegroundColor Green
            $pyOk = $true
        } else {
            Write-Host "      Python $verLine bulundu ama 3.9+ gerekli." -ForegroundColor Red
        }
    }
} catch {}

if (-not $pyOk) {
    Write-Host ""
    Write-Host "Python kurulu degil (veya yanlis surum)." -ForegroundColor Red
    Write-Host ""
    Write-Host "Yapilacaklar:"
    Write-Host "  1. https://www.python.org/downloads/  adresine git"
    Write-Host "  2. 'Download Python 3.x' butonuna bas, indirileni cift tikla"
    Write-Host "  3. KURULUM EKRANININ ALT KISMINDA 'Add Python to PATH'" -ForegroundColor Yellow
    Write-Host "     kutusunu MUTLAKA isaretle, sonra 'Install Now'"               -ForegroundColor Yellow
    Write-Host "  4. PowerShell'i kapatip yeniden ac"
    Write-Host "  5. Bu betigi tekrar calistir: .\setup.ps1"
    Write-Host ""
    exit 1
}

# ----- 2. Paketler -----
Section 2 4 "Python paketleri kuruluyor (ccxt, Flask, ...)"
& python -m pip install --quiet --upgrade pip
if ($LASTEXITCODE -ne 0) {
    Write-Host "      pip upgrade hata!" -ForegroundColor Red
    exit 1
}
& python -m pip install --quiet -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "      pip install hata! Internet baglantisini / firewall'u kontrol edin." -ForegroundColor Red
    exit 1
}
Write-Host "      OK" -ForegroundColor Green

# ----- 3. config.yaml -----
Section 3 4 "config.yaml hazirlaniyor"
if (Test-Path "config.yaml") {
    Write-Host "      config.yaml zaten var, dokunulmadi." -ForegroundColor Yellow
} else {
    Copy-Item "config.example.yaml" "config.yaml"
    $secret = (& python -c "import secrets; print(secrets.token_hex(32))").Trim()
    $cfg = Get-Content "config.yaml" -Raw -Encoding UTF8
    $cfg = $cfg -replace 'secret_key: ""', ('secret_key: "' + $secret + '"')
    [System.IO.File]::WriteAllText((Resolve-Path "config.yaml"), $cfg, [System.Text.UTF8Encoding]::new($false))
    Write-Host "      config.yaml olusturuldu, secret_key uretildi." -ForegroundColor Green
}

# ----- 4. dizinler -----
Section 4 4 "Veri/log dizinleri"
New-Item -ItemType Directory -Force -Path "data","logs" | Out-Null
Write-Host "      OK" -ForegroundColor Green

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Kurulum tamam!"                                 -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Sonraki adimlar:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  1) config.yaml'i bir editorle (Notepad, VS Code) ac ve doldur:"
Write-Host "       - exchanges.whitebit.api_key / api_secret"
Write-Host "       - exchanges.mexc.api_key / api_secret"
Write-Host "       - telegram.bot_token / chat_id  (opsiyonel)"
Write-Host "       - web.username / password       (paneldeki giris)"
Write-Host ""
Write-Host "  2) Botu baslat:"
Write-Host "       python main.py" -ForegroundColor Cyan
Write-Host ""
Write-Host "  3) Tarayicidan ac:"
Write-Host "       http://127.0.0.1:5000" -ForegroundColor Cyan
Write-Host ""
Write-Host "DIKKAT: paper_trading varsayilan olarak TRUE." -ForegroundColor Yellow
Write-Host "        Gercek emir gondermez. Once kac saat boyle calistirip" -ForegroundColor Yellow
Write-Host "        davranisi izleyin. Sonra panelden -> Ayarlar -> Trading -> " -ForegroundColor Yellow
Write-Host "        Paper trading toggle'ini kapatin."                            -ForegroundColor Yellow
Write-Host ""
