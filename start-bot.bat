@echo off
chcp 65001 > nul
title Arbitaj Bot
cd /d "%~dp0"

echo.
echo ================================================
echo   Arbitaj Bot baslatiliyor...
echo ================================================
echo.

if not exist ".python\python.exe" (
    echo HATA: .python\python.exe bulunamadi.
    echo.
    echo Antivirus dosyayi silmis olabilir. Cozum icin:
    echo   antivirus-istisna-ekle.bat dosyasini SAG TIK -^>
    echo   "Yonetici olarak calistir" ile baslatin, sonra programi yeniden kurun.
    echo.
    pause
    exit /b 1
)

if not exist "config.yaml" (
    echo Ilk acilis: config olusturuluyor...
    ".python\python.exe" _post_install.py
    if errorlevel 1 (
        echo HATA: Ilk kurulum tamamlanamadi.
        pause
        exit /b 1
    )
    echo.
)

REM Tarayiciyi 5 saniye sonra ac (paralel, sadece bir kez)
start "" /b cmd /c "timeout /t 5 /nobreak > nul & start http://127.0.0.1:5000"

echo Panel acilacak: http://127.0.0.1:5000
echo.
echo Giris bilgileri:
echo   Kullanici: admin
echo   Sifre:     change-me
echo.
echo NOT: Bu pencereyi KAPATMAYIN. Bot bu pencerede calisir.
echo      Durdurmak icin Ctrl+C veya pencereyi kapatin.
echo      Cokerse otomatik yeniden baslar (watchdog aktif).
echo.
echo ================================================
echo.

set RETRY=0

:loop
".python\python.exe" main.py
set EXITCODE=%ERRORLEVEL%

if "%EXITCODE%"=="0" goto :normalexit
if "%EXITCODE%"=="42" goto :applyupdate

REM Beklenmedik cikis (cokme/internet kesintisi) -> otomatik yeniden baslat
set /a RETRY+=1
if %RETRY% GEQ 5 goto :toomany
echo.
echo [UYARI] Bot beklenmedik sekilde durdu (kod %EXITCODE%).
echo         10 saniye sonra otomatik yeniden baslatiliyor... (deneme %RETRY%/5)
timeout /t 10 /nobreak > nul
echo.
goto :loop

:toomany
echo.
echo ================================================
echo [HATA] Bot 5 kez ust uste cokti. Otomatik yeniden baslatma durduruldu.
echo Sebebini gormek icin logs\bot.log dosyasini kontrol edin.
echo Sik sebepler: internet yok, parite hatasi, API anahtari gecersiz.
echo ================================================
goto :end

:applyupdate
echo.
echo ================================================
echo   GUNCELLEME UYGULANIYOR...
echo ================================================
if exist "_update_staging" (
    xcopy /e /y /i /q "_update_staging\*" "." > nul
    rmdir /s /q "_update_staging"
    echo Guncelleme uygulandi. Yeni surumle yeniden baslatiliyor...
) else (
    echo UYARI: _update_staging bulunamadi, guncelleme atlandi.
)
echo.
set RETRY=0
timeout /t 2 /nobreak > nul
goto :loop

:normalexit
echo.
echo Bot normal sekilde durduruldu.

:end
echo.
echo Cikmak icin bir tusa basin...
pause > nul
