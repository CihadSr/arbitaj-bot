# 🔄 Otomatik Güncelleme Kurulumu (CIHAD için)

Bu sistemle müşterinin botu **kendini günceller** — bir daha WeTransfer'den indirtmene gerek yok.
Sen yeni sürümü GitHub'a yüklersin, tüm müşterilerin botu panelde "Güncelle" butonu gösterir.

---

## 🧠 Nasıl çalışır?

1. Müşterinin botu, açılışta ve saatte bir, senin belirlediğin bir adresten `version.json` okur.
2. Oradaki sürüm, müşterinin sürümünden yüksekse → panelde **"Yeni sürüm hazır — Güncelle"** banner'ı çıkar.
3. Müşteri "Güncelle"ye basar → bot küçük bir kod paketi (~50 KB) indirir, kendini değiştirir, ~15 sn'de yeniden başlar.
4. Gömülü Python (25 MB) indirilmez — sadece değişen kod iner, hızlıdır.

---

## ⚙️ BİR KERELİK KURULUM (GitHub — ücretsiz)

### 1. GitHub hesabı + repo aç
1. https://github.com → ücretsiz hesap aç (yoksa)
2. Sağ üst **+ → New repository**
3. İsim: `arbitaj-bot` → **Private** seçebilirsin → **Create repository**
4. Repo adresin: `github.com/KULLANICI_ADIN/arbitaj-bot`

### 2. config.example.yaml'a güncelleme adresini yaz
Müşteriye gidecek installer'ın bu adresi bilmesi gerekir. `config.example.yaml` dosyasında:
```yaml
update:
  check_url: "https://github.com/KULLANICI_ADIN/arbitaj-bot/releases/latest/download/version.json"
  auto_check: true
```
(`KULLANICI_ADIN`'ı kendi GitHub kullanıcı adınla değiştir.)

### 3. Installer'ı bu adresle bir kez derle
`installer.iss`'i F9 ile derle (veya bana söyle, derleyeyim). Artık müşteriye gidecek
installer otomatik güncellemeye hazır. Bunu müşteriye gönder.

✅ Bu adımları **bir kere** yaparsın.

---

## 🚀 HER YENİ SÜRÜMDE (5 dakika)

Bota yeni özellik/düzeltme eklediğimizde:

### 1. Sürümü yükselt
`VERSION` dosyasını aç, numarayı artır:
```
1.0.9   →   1.1.0
```

### 2. Güncelleme paketini oluştur
PowerShell'de proje klasöründe:
```powershell
powershell -ExecutionPolicy Bypass -File .\build-update.ps1 -GitHubUser "KULLANICI_ADIN" -Repo "arbitaj-bot" -Notes "Yeni risk profili eklendi"
```
Bu `guncelleme\` klasöründe 2 dosya üretir:
- `version.json`
- `arbitaj-update.zip`

### 3. GitHub Release'e yükle
1. Repo sayfanda sağda **Releases → Create a new release** (veya **Draft a new release**)
2. **Tag**: `latest` yaz (her sürümde aynı tag'i kullan — "latest" sabit kalsın)
   - GitHub "tag silinip yeniden mi oluşturulsun" sorabilir → eski "latest" release'i silip yenisini oluştur, ya da mevcut release'i **Edit** edip dosyaları değiştir.
3. **Attach binaries**: `version.json` ve `arbitaj-update.zip` dosyalarını sürükle-bırak
4. **Publish release**

### 4. Bitti
Tüm müşterilerin botu en geç 1 saat içinde (veya paneli yenileyince) yeni sürümü görür ve "Güncelle" diyebilir.

---

## 📋 ÖZET

| Ne zaman | Ne yaparsın |
|---|---|
| **İlk kurulum** | GitHub repo aç + check_url'i config.example.yaml'a yaz + installer derle (bir kez) |
| **Her yeni sürüm** | VERSION'u artır → build-update.ps1 çalıştır → 2 dosyayı GitHub Release'e yükle |
| **Müşteri** | Panelde "Güncelle" butonuna basar, gerisi otomatik |

---

## ⚠️ Notlar

- **Sadece kod güncellenir.** Python'un kendisi veya yeni bir Python paketi (bağımlılık) eklenirse, o sürüm için **tam installer** göndermen gerekir (build-update yetmez). Böyle bir durumda sana söylerim.
- **Private repo** kullanıyorsan: GitHub Release dosyaları (assets) private repo'da da **herkese açık** indirilebilir mi? Hayır — private repo'da release asset'leri de token ister. Otomatik güncellemenin token'sız çalışması için repo'yu **Public** yapman ya da asset'leri public bir yere (örn. ayrı bir public repo, veya bir CDN) koyman gerekir. **En kolayı: repo'yu Public yap** (kod görünür ama config/anahtarlar zaten repoda değil).
- Test için: WeTransfer'den ilk kurulumu gönderirsin; sonraki tüm güncellemeler otomatik.
- Müşteri panelde sol altta **"Sürüm X"** görür; yeni sürüm gelince üstte mavi banner çıkar.

---

## 🆘 Takılırsan

"GitHub release nasıl oluşturulur" veya "build-update hata verdi" gibi durumlarda bana
ekran görüntüsüyle söyle, adım adım yardım ederim. İlk release'i birlikte yapabiliriz.
