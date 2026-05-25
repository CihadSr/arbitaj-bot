@echo off
chcp 65001 > nul
title Arbitaj Bot - Durdur
cd /d "%~dp0"

echo Bot durduruluyor...
echo.

REM Sadece bu klasordeki Python'u oldur (sistem Python'una dokunma)
for /f "tokens=*" %%i in ('wmic process where "name='python.exe' and ExecutablePath like '%%arbitaj-bot%%'" get ProcessId /value 2^>nul ^| find "ProcessId"') do (
    set %%i
)

if defined ProcessId (
    taskkill /F /PID %ProcessId% > nul 2>&1
    echo Bot durduruldu (PID %ProcessId%).
) else (
    REM Fallback: tum python.exe surecleri ara
    tasklist | findstr /i "python.exe" > nul
    if errorlevel 1 (
        echo Calisir bot bulunamadi.
    ) else (
        echo Uyari: arbitaj-bot Python sureci bulunamadi. Diger python.exe'leri kontrol edin.
    )
)

echo.
timeout /t 3 > nul
