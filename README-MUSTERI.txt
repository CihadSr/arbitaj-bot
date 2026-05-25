================================================================
  ARBITAJ BOT - MUSTERI KULLANIM KILAVUZU
================================================================

  Sayin Musterimiz,
  Botunuzu kullanmaya basladiginizda ilk acilista bir sihirbaz
  size adim adim eslik edecek. Bu dosya kisa bir referanstir.


================================================================
  1) BOTU BASLATMA
================================================================

  - Masaustundeki "Arbitaj Bot" kisayoluna CIFT TIKLAYIN
  - VEYA Baslat menusu -> Arbitaj Bot

  Bot bir siyah komut penceresinde baslar ve 4 saniye sonra
  tarayicinizda panel otomatik acilir.

  Panel adresi:  http://127.0.0.1:5000


================================================================
  2) ILK GIRIS
================================================================

  Kullanici adi:  admin
  Sifre:          change-me

  ! Guvenlik icin ilk girisinizden sonra mutlaka degistirin:
    Ayarlar -> Panel -> Sifre


================================================================
  3) ILK KURULUM SIHIRBAZI
================================================================

  Ilk girisinizde 5 adimli bir sihirbaz acilir:

  Adim 1 - Hosgeldiniz
  Adim 2 - WhiteBit API anahtari
           https://whitebit.com/profile/api-keys
           "Trading" izni ACIK, "Withdraw" izni KAPALI
  Adim 3 - MEXC API anahtari
           https://www.mexc.com/user/openapi
           "Spot Trading" ACIK, "Withdraw" KAPALI
  Adim 4 - Telegram bildirimleri (opsiyonel - atlayabilirsiniz)
  Adim 5 - Parite (orn. BTC/USDT) ve trade ayarlari

  Her API anahtarini girdikten sonra "Baglantiyi test et"
  butonuna basarak anahtarinizin calistigini dogrulayin.


================================================================
  4) PAPER (DEMO) MOD
================================================================

  Bot varsayilan olarak PAPER MODE ile gelir. Yani:

  - GERCEK EMIR GONDERMEZ
  - Borsalardan canli fiyat cekip simule eder
  - Sahte bakiye uzerinden gostermelik trade'ler yapar

  Bunun amaci: gercek paraya gecmeden once botun davranisini
  birkac saat / gun izleyip emin olmaniz.

  Gercek emir gondermek icin:
    Ayarlar -> Trading -> "Paper trading" toggle'ini KAPATIN


================================================================
  5) BOTU DURDURMA
================================================================

  Uc yontem:
  a) Bot komut penceresine tiklayip Ctrl+C
  b) Pencereyi sag ust X'ten kapatin
  c) Baslat menusu -> "Arbitaj Bot Durdur" kisayolu


================================================================
  6) PANEL OZELLIKLERI
================================================================

  Sol mendude 4 sekme:

  - Dashboard:  KPI'lar, anlik spread, kontrol butonlari
  - Islemler:   Tum trade gecmisi (CSV indirme)
  - Ayarlar:    Parite, esik, API anahtarlari, Telegram, sifre
  - Loglar:     Canli log akisi


================================================================
  7) ANTIVIRUS UYARISI (cikabilir)
================================================================

  Windows Defender veya baska bir antivirus, embedded Python
  (.python\python.exe) dosyasini bazen "supheli" olarak isaretler.
  Bu YANLIS POZITIF bir uyaridir, dosya zararsizdir.

  Belirtisi:
  - Bot bir gun calisirken sonra aniden "kurulum eksik" diyor
  - Kurulum klasorunde python.exe kaybolmus oluyor

  Cozum (gerekirse uygulayin):
  - Kurulum klasorunde "antivirus-istisna-ekle.bat" dosyasini
    SAG TIK -> "Yonetici olarak calistir"
  - Onay verin, Windows Defender klasoru tarama disinda birakir
  - Bot bir daha bu sorunla karsilasmaz

  Onemli not: Bu istisna SADECE bu klasor icin gecerlidir,
  bilgisayarinizin geneli korunmaya devam eder.


================================================================
  8) ONEMLI GUVENLIK
================================================================

  - API anahtarlarini SADECE bu bilgisayarda kullanin
  - Anahtarlarda WITHDRAW (cekme) yetkisi OLMAMALI
  - Bilgisayariniz baska kullanicilarla paylasiliyorsa
    Windows sifresi koyun
  - config.yaml dosyasini kimseyle paylasmayin


================================================================
  9) SIK SORULAN HATALAR
================================================================

  Q: "Panel acilmadi"
  A: Tarayicidan elle http://127.0.0.1:5000 yazin.
     Hala acilmiyorsa Windows Defender Firewall'u kontrol edin.

  Q: "API key invalid"
  A: Anahtari yanlis kopyaladiniz veya yanlis izinle olusturdunuz.
     Anahtari iptal edip yenisini olusturun.

  Q: "Pair yok"
  A: Sectiginiz parite o borsada listeli degil. Iki borsada
     ortak olan bir parite secin (orn. BTC/USDT, ETH/USDT).

  Q: "Insufficient balance"
  A: Borsada yeterli bakiye yok. Coin tarafinda en az 1 birim
     coin, para tarafinda en az 'fixed_buy_usdt' kadar USDT
     bulunmali.


================================================================
  10) DESTEK
================================================================

  Sorun yasarsaniz sat?n alma kanalindan baglanti kurun.


================================================================
