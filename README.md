# WhiteBit ↔ MEXC Arbitraj Botu

İki borsa (WhiteBit + MEXC) arasında aynı paritenin fiyat farkını kullanan otomatik arbitraj botu.

## Çalışma Mantığı

1. Bot, seçili paritenin (örn. `HD/USDT`) iki borsadaki en iyi alış/satış fiyatlarını sürekli izler.
2. Bakiyeleri okuyarak hangi borsada **coin**, hangisinde **USDT** olduğunu tespit eder.
3. Komisyonlar düşülmüş **net spread** belirlenen eşiği geçince:
   - Coin tarafındaki borsada **tüm coin bakiyesini** market satar.
   - Para tarafındaki borsada **sabit USDT tutarı** kadar market alır.
4. Trade sonrası roller yer değiştirir; döngü devam eder.
5. Aradaki fark (örn. 103$ satış − 100$ alış = 3$) para tarafında birikerek **kâr** olur.

## Kurulum

```powershell
python -m pip install -r requirements.txt
Copy-Item config.example.yaml config.yaml
# config.yaml'ı düzenle: API key'leri, parite, eşik, alım tutarı, Telegram
python main.py
```

Web panel: `http://127.0.0.1:5000`

## Güvenlik

- API anahtarlarını **çekme (withdraw) yetkisi olmadan** oluştur.
- `config.yaml` `.gitignore`'da, repo'ya gönderilmez.
- İlk testleri `paper_trading: true` ile yap.

## Dizinler

```
src/
├── exchanges/   # WhiteBit + MEXC ccxt wrapper
├── core/        # Spread, state, trader, ana döngü
├── notify/      # Telegram
├── web/         # Flask dashboard
└── utils/       # log, db
data/            # state.json, trades.db
logs/            # bot.log
```
