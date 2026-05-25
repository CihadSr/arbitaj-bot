; ============================================================
; Arbitaj Bot â€” Inno Setup Installer Scripti
; ============================================================
; Bu dosyayi Inno Setup Compiler ile derleyerek tek-dosya
; "ArbitajBotSetup.exe" kurulumu uretilir.
;
; Derlemek icin:
;   1) https://jrsoftware.org/isdl.php adresinden Inno Setup 6+ kur
;   2) Bu .iss dosyasini cift tikla -> "Compile" (F9)
;   3) ciktilar\ArbitajBotSetup.exe olarak uretir
;
; ============================================================

#define MyAppName         "Arbitaj Bot"
#define MyAppVersion      "1.0.9"
#define MyAppPublisher    "CIHAD"
#define MyAppExeName      "start-bot.bat"
#define MyAppIcon         "" ; opsiyonel: .ico yolu

[Setup]
AppId={{8F2A4C8B-7E5A-4B5F-9D2C-3A1B6F8E9C2D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL=https://github.com/
; Ã–NEMLÄ°: Per-user install kullaniyoruz. Bot calisirken config.yaml + data + logs
; yazmak zorunda. Program Files icine yazma yetkisi olmaz. Bunun yerine
; kullanicinin LocalAppData/Programs altina kuruyoruz (yazma serbest).
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
AllowNoIcons=yes
OutputDir=ciktilar
OutputBaseFilename=ArbitajBotSetup
SetupIconFile=
Compression=lzma2/ultra
SolidCompression=yes
WizardStyle=modern
; lowest = kullanici yetkisi yeterli, UAC pop-up cikmaz
PrivilegesRequired=lowest
; Override izni vermiyoruz; yanlislikla Program Files'a kurmasinlar
LanguageDetectionMethod=none
ShowLanguageDialog=no
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

; Tasks bolumu KASITLI olarak bos. Tum kisayollar [Icons]'ta zorunlu olarak
; olusturuluyor - musteri farkinda olmadan atlayamasin.
[Tasks]

[Files]
; Gomulu Python (zorunlu)
Source: ".python\*"; DestDir: "{app}\.python"; Flags: ignoreversion recursesubdirs createallsubdirs

; Bot kaynak kodu (zorunlu)
Source: "src\*"; DestDir: "{app}\src"; Flags: ignoreversion recursesubdirs createallsubdirs; \
    Excludes: "__pycache__\*,*.pyc"

; Giris noktasi + config sablonu + baslatici scriptler
Source: "main.py";                  DestDir: "{app}"; Flags: ignoreversion
Source: "_post_install.py";         DestDir: "{app}"; Flags: ignoreversion
Source: "VERSION";                  DestDir: "{app}"; Flags: ignoreversion
Source: "config.example.yaml";      DestDir: "{app}"; Flags: ignoreversion
Source: "requirements.txt";         DestDir: "{app}"; Flags: ignoreversion
Source: "start-bot.bat";            DestDir: "{app}"; Flags: ignoreversion
Source: "stop-bot.bat";             DestDir: "{app}"; Flags: ignoreversion
Source: "antivirus-istisna-ekle.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "KULLANIM-REHBERI.html";    DestDir: "{app}"; Flags: ignoreversion
Source: "README-MUSTERI.txt";       DestDir: "{app}"; Flags: ignoreversion isreadme

[Dirs]
Name: "{app}\data"; Permissions: users-modify
Name: "{app}\logs"; Permissions: users-modify

[Icons]
; Tum kisayollar ZORUNLU (Tasks degil) - musteri hicbir adimda atlamasin
Name: "{autodesktop}\{#MyAppName}";        Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autoprograms}\{#MyAppName}";       Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autoprograms}\{#MyAppName} Durdur"; Filename: "{app}\stop-bot.bat";    WorkingDir: "{app}"
Name: "{autoprograms}\{#MyAppName} Kullanim Rehberi"; Filename: "{app}\KULLANIM-REHBERI.html"
Name: "{group}\{#MyAppName}";              Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\{#MyAppName} Durdur";       Filename: "{app}\stop-bot.bat";    WorkingDir: "{app}"
Name: "{group}\Kullanim Rehberi";          Filename: "{app}\KULLANIM-REHBERI.html"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Kurulum sonrasi botu hemen baslat"; \
    Flags: postinstall skipifsilent nowait shellexec; WorkingDir: "{app}"

[UninstallDelete]
; Kullanici verisi: log + state + db
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\data"
Type: files;          Name: "{app}\config.yaml"
; Python cache
Type: filesandordirs; Name: "{app}\src\__pycache__"
Type: filesandordirs; Name: "{app}\src\core\__pycache__"
Type: filesandordirs; Name: "{app}\src\exchanges\__pycache__"
Type: filesandordirs; Name: "{app}\src\notify\__pycache__"
Type: filesandordirs; Name: "{app}\src\web\__pycache__"
Type: filesandordirs; Name: "{app}\src\utils\__pycache__"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
end;





