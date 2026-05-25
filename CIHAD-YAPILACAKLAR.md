# 📋 CİHAD — Senin Yapacakların (Detaylı)

Bu listeyi yukarıdan aşağıya **sırayla** takip et. Her adımı ayrı ayrı anlatacağım.

---

## 🎯 Hedef nedir?

Şu an proje klasöründe **çalışan bir bot** var. Ama bunu olduğu gibi müşteriye gönderemezsin çünkü:
- Müşterinin Python kurması, paket yüklemesi, config açması gerekirdi (zor)
- Onun yerine **tek bir `.exe` dosyası** hazırlayacağız
- Müşteri sadece o `.exe`'ye çift tıklayacak, bilgisayarına kurulacak, masaüstüne kısayol gelecek, **WhatsApp gibi düşün**

Bu `.exe` dosyasına **"installer"** veya **"kurulum paketi"** denir. Onu üretmek için bir program lazım: **Inno Setup**.

---

## 📌 ADIM 1 — Inno Setup'ı bilgisayarına kur (15 dakika, BİR KEZ)

> **Bu nedir?** Inno Setup, projeyi `.exe` installer'a çeviren bir Windows programı. Tıpkı Word ile döküman yapmak gibi: bizim `installer.iss` dosyamız bir "tarif", Inno Setup onu pişirip bize `.exe` veriyor.

### 1.1 — İndir

1. Tarayıcıdan şu siteye git: **https://jrsoftware.org/isdl.php**
2. Sayfada yeşil bir **"innosetup-6.x.x.exe"** linki var (örn. innosetup-6.4.0.exe). **Ona tıkla** ve indir.
3. İndirilenler klasöründe ~6 MB'lık bir `.exe` görmeli sin.

### 1.2 — Kur

1. İndirdiğin `.exe`'ye **çift tıkla**
2. Windows'un "Bu uygulamanın değişiklik yapmasına izin veriyor musunuz?" sorusuna **Evet** de
3. **Dili seç**: English (Türkçe yok, sorun değil; sadece kurulum sırasında lazım)
4. License Agreement → **I accept** → Next
5. Destination Location → varsayılan bırak (`C:\Program Files (x86)\Inno Setup 6\`) → Next
6. Tüm sonraki ekranları **Next** ile geç, sonunda **Install** → birkaç saniye sürer
7. Son ekranda **Finish** — Inno Setup açılır (kapatabilirsin, dert etme)

### 1.3 — Kurulduğunu doğrula

Masaüstünde veya Başlat menüsünde **"Inno Setup Compiler"** kısayolu görmeli sin.

✅ Bu adımı bir kere yaparsın, bir daha gerekmez.

---

## 📌 ADIM 2 — Test botunu durdur (1 dakika)

> **Neden?** Şu an arkaplanda bir `python.exe` çalışıyor (paneli görmen için ben başlatmıştım). Installer derlerken `.python\` klasörünü kopyalayacak; çalışan dosyalar kopyalanamayabilir.

### 2.1 — Görev Yöneticisi'ni aç

- Klavyeden **Ctrl + Shift + Esc** tuşlarına bas
- Veya görev çubuğuna sağ tık → **"Görev Yöneticisi"**

### 2.2 — Botu kapat

- Açılan pencerede **"Detaylar"** sekmesine geç (alt kısımda)
- Listede **`python.exe`** ara — birden fazla olabilir
- Dosya konumu (Path) `arbitaj-bot` içeren olanı bul (büyük ihtimalle tek tane)
- Üzerine sağ tık → **"Görevi sonlandır"**

### 2.3 — Doğrula

PowerShell'de şu komutu çalıştırarak kontrol edebilirsin (ben de senin için kontrol edebilirim, sadece söyle):
```powershell
Get-Process python | Where-Object { $_.Path -like "*arbitaj-bot*" }
```
Çıktı **boş** olmalı.

---

## 📌 ADIM 3 — Installer'ı derle (5 dakika)

### 3.1 — installer.iss'i aç

1. **Dosya Gezgini**'ni aç (Windows + E)
2. `C:\Users\cihat\OneDrive\Masaüstü\arbitaj-bot\` klasörüne git
3. **`installer.iss`** dosyasını **çift tıkla**
4. **Inno Setup Compiler** programı açılır, dosyanın içeriğini gösterir (üstte mavi şeritli editör)

### 3.2 — Derle (Compile)

Programın üstündeki menüden veya tuşlardan birini kullan:

- **Yöntem A**: Klavyeden **F9** tuşuna bas
- **Yöntem B**: Üst menüden **Build → Compile**
- **Yöntem C**: Yeşil "play" ▶ ikonuna tıkla (üst toolbar'da)

Alt kısımda bir ilerleme çubuğu görürsün:
```
Compiling...
Compressing files: 45%
Compressing files: 89%
Successful compile (15.23 sec, 1 files created)
```

⚠️ Eğer **"file not found"** veya **"access denied"** gibi hata verirse:
- Adım 2'yi tekrar yap (çalışan python.exe'yi öldür)
- Tekrar derle

### 3.3 — Ürünü kontrol et

Derleme bittiyse proje klasöründe yeni bir alt klasör oluşur:

```
arbitaj-bot\
  ├── ciktilar\                  ← YENİ klasör
  │   └── ArbitajBotSetup.exe    ← MÜŞTERİYE GÖNDERECEĞİN DOSYA (~25 MB)
  ├── installer.iss
  ├── ...
```

✅ İşte bu! Müşteriye göndereceğin **tek dosya** bu.

---

## 📌 ADIM 4 — Installer'ı kendi makinende test et (10 dakika)

> **Neden?** Müşteriye göndermeden önce kurulumun düzgün çalıştığından emin olmalısın.

### 4.1 — Test ortamı hazırla

1. **`ArbitajBotSetup.exe`**'yi `ciktilar\` klasöründen alıp **Masaüstü**'ne kopyala
   (Hem orijinali yerinde kalsın, hem test için ayrı bir yerde olsun)

### 4.2 — Kur

1. Masaüstündeki **`ArbitajBotSetup.exe`**'ye **çift tıkla**
2. ⚠️ Windows SmartScreen "Bilinmeyen yayımcı" uyarısı verebilir:
   - "Daha fazla bilgi" → "**Yine de çalıştır**" tıkla
   - (Bu normal; Code Signing sertifikan yok, müşteride de aynı uyarı çıkacak — onlara önceden söyle)
3. Kurulum sihirbazı açılır (Türkçe):
   - **İleri** → kurulum konumu (varsayılan: `C:\Users\cihat\AppData\Local\Programs\Arbitaj Bot\`) → **İleri**
   - "Masaüstüne kısayol oluştur" işaretli → **İleri** → **Yükle**
   - Birkaç saniye sürer
4. Son ekran: "Kurulum sonrası botu hemen başlat" işaretli → **Bitir**

### 4.3 — İlk açılış senaryosunu test et

Bitir'e basınca:
1. Siyah bir komut penceresi açılmalı ("Arbitaj Bot başlatılıyor...")
2. **4 saniye sonra tarayıcı otomatik açılmalı** → `http://127.0.0.1:5000`
3. Login sayfası → `admin` / `change-me` ile gir
4. **Otomatik olarak Kurulum Sihirbazı açılmalı** (5 adımlı)
5. Sihirbazda sağ alttaki **"Şimdilik atla"** ile geç → dashboard görmeli sin
6. Dashboard'da "PAPER MODE" etiketi olmalı, paneller boş ama düzenli

### 4.4 — Kaldır (test bittiyse)

1. **Başlat menüsü** → "Programlar ve Özellikler" yaz, aç
2. **Arbitaj Bot**'u bul → **Kaldır**
3. Masaüstündeki `ArbitajBotSetup.exe` ve kısayolu da sil

✅ Test başarılıysa, ürünün hazır demektir.

---

## 📌 ADIM 5 — Müşteriye gönder (1 dakika)

Müşteriye **TEK dosyayı** gönder: **`ciktilar\ArbitajBotSetup.exe`**

Gönderme yöntemleri (dosya 25 MB, WhatsApp limiti aşılır):
- **WeTransfer** (https://wetransfer.com) — 2 GB'a kadar ücretsiz, link gönderirsin
- **Google Drive** / **Dropbox** — yükle, paylaş linki gönder
- **TelegramX** veya **Discord** ile direkt dosya

Müşteriye söyle:
> "ArbitajBotSetup.exe'ye çift tıkla. Windows 'bilinmeyen yayımcı' diye uyarırsa 'Daha fazla bilgi → Yine de çalıştır' de. Geri kalanı sihirbaz adım adım anlatacak."

İsteğine bağlı olarak `README-MUSTERI.txt` dosyasını da ekleyebilirsin (installer içinde zaten var, ayrıca göndermesen olur).

---

## ✅ ÖZET — KISA LİSTE

| # | Yapacağın | Süre | Tekrarlanır mı? |
|---|---|---|---|
| 1 | Inno Setup kur | 15 dk | Bir kere |
| 2 | `python.exe`'leri öldür | 1 dk | Her derleme öncesi |
| 3 | `installer.iss` → F9 ile derle | 5 dk | Yeni sürüm için |
| 4 | Üretilen `.exe`'yi test et | 10 dk | Her sürüm |
| 5 | Müşteriye gönder | 1 dk | Her sürüm |

---

## 🆘 SIK ÇIKAN SORUNLAR

### "Inno Setup açılmıyor"
- Bilgisayarını yeniden başlat
- Tekrar https://jrsoftware.org/isdl.php adresinden indir

### "F9'a basınca compile butonu aktif değil"
- `installer.iss` dosyasını çift tıkladığından emin ol — boş bir Inno Setup penceresinde olabilirsin
- Üst menüden **File → Open** ile `installer.iss`'i aç

### Compile sırasında "Cannot open file ... python.exe"
- `python.exe` hâlâ çalışıyor. Görev Yöneticisi → tüm `python.exe`'leri kapat → tekrar dene

### Compile sırasında "File not found: .python\..."
- `.python\` klasörü silinmiş veya yer değiştirmiş. Proje klasörünün tam yapısını kontrol et:
  ```
  arbitaj-bot\
    ├── .python\        ← olmalı
    ├── src\            ← olmalı
    ├── main.py
    ├── config.example.yaml
    ├── start-bot.bat
    ├── stop-bot.bat
    ├── README-MUSTERI.txt
    ├── installer.iss
  ```

### Müşteri "Windows SmartScreen engelledi" diyor
- Normal. Yeni installer'ların Windows tarafından tanınması zaman alır
- Müşteriye: "Daha fazla bilgi" → "Yine de çalıştır"
- Kalıcı çözüm: Code Signing sertifikası (~50 USD/yıl, ileride yapabilirsin)

---

## 💡 İLERİDE YAPABİLECEĞİN İŞLER (opsiyonel, şu an gerekmiyor)

Aşağıdakiler "iyi olur ama olmasa da olur" şeyler. Müşteri ilk versiyonu kullanırken sen bunları geliştirebilirsin:

### A. Default değerleri özelleştir
`config.example.yaml`'ı açıp şunları değiştir, sonra Adım 3'ten Compile et:

```yaml
pair: "BTC/USDT"           # Müşterinin tercih ettiği parite
fixed_buy_usdt: 100.0      # Default alım tutarı
min_spread_pct: 0.6        # Default eşik
web:
  password: "daha-guvenli-bir-sifre"  # Default panel şifresi
```

### B. Logo/ikon ekle
1. Bir `.ico` dosyası bul (örn. https://convertio.co/png-ico/ ile PNG'yi çevir)
2. Proje köküne `app.ico` adıyla koy
3. `installer.iss` içinde şu satırı bul:
   ```
   SetupIconFile=
   ```
   ve değiştir:
   ```
   SetupIconFile=app.ico
   ```
4. Tekrar Compile

### C. Yeni sürüm yayınla
Kodda bir güncelleme yaptıysan:
1. `installer.iss` içinde `MyAppVersion "1.0.0"` satırını bul → `"1.0.1"` yap
2. Tekrar Compile → yeni `.exe`
3. Müşteriye yeni .exe gönder, üstüne kurar — config'i ve verileri korunur

### D. Code Signing (profesyonel görünüm)
Windows SmartScreen uyarısını kaldırmak için. Maliyetli (~50-300 USD/yıl).
Şu an gerekli değil, müşteri başlangıçta tek uyarıyı geçer.

---

## 📞 Takıldığın yerde

Hangi adımda kaldığını söyle, anlık olarak nasıl ilerleyeceğini gösteririm. Örn:
- "Inno Setup indirdim ama kurulum bitince hiçbir şey olmadı" → birlikte bakalım
- "F9'a bastım ama hata aldım" → hatanın metnini yapıştır
- "Test installer çalıştı, müşteriye nasıl göndereyim" → WeTransfer link yardımı
