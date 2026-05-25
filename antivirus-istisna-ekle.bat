@echo off
chcp 65001 > nul
title Arbitaj Bot - Antivirus Istisnasi Ekle

REM Admin yetkisi gerekir, kullanici onaylasin (UAC)
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    echo Bu islem yonetici yetkisi gerektirir.
    echo Sag tikla -> "Yonetici olarak calistir" secenegi ile baslatin.
    echo.
    echo Veya su komutu calistirin:
    echo   powershell -Command "Start-Process '%~f0' -Verb RunAs"
    echo.
    pause
    exit /b 1
)

echo.
echo ================================================
echo   Arbitaj Bot - Windows Defender Istisnasi
echo ================================================
echo.
echo Bu script asagidaki klasoru Windows Defender taramasinin
echo disinda birakir, boylece embedded Python (.python\python.exe)
echo yanlislikla silinmez:
echo.
echo   %LOCALAPPDATA%\Programs\Arbitaj Bot
echo.
echo NOT: Bu sadece BU klasor icin gecerli. Sistemin genel
echo guvenligi etkilenmez. Bot calismadiginda kaldirin.
echo.
set /p ONAY="Devam etmek istiyor musunuz? (E/H): "
if /i not "%ONAY%"=="E" (
    echo Iptal edildi.
    pause
    exit /b 0
)

echo.
echo Istisna ekleniyor...
powershell -Command "Add-MpPreference -ExclusionPath '%LOCALAPPDATA%\Programs\Arbitaj Bot' -ErrorAction Stop; Write-Host 'OK - Istisna eklendi' -ForegroundColor Green"
if %errorLevel% NEQ 0 (
    echo HATA: Istisna eklenemedi.
    pause
    exit /b 1
)

echo.
echo Mevcut istisna listesi:
powershell -Command "(Get-MpPreference).ExclusionPath"

echo.
echo Bittiyse istisna kaldirmak icin:
echo   Windows Guvenligi -^> Virus ve tehdit korumasi -^> Ayarlari yonet
echo   -^> Hariclar ekle/kaldir
echo.
pause
