from ._ccxt_helper import CcxtClient


class MexcClient(CcxtClient):
    name = "mexc"
    ccxt_id = "mexc"
    # MEXC spot market BUY quoteOrderQty (USDT cinsinden) destekler.
    supports_quote_buy = True

    def __init__(self, api_key: str, api_secret: str):
        super().__init__(api_key, api_secret)
        # MEXC'in fetch_currencies (load_markets içinde otomatik çağrılır)
        # private bir endpoint kullanır ve API key gerektirir. Bizim ihtiyacımız
        # yok — markets ve orderbook public. Devre dışı bırakıyoruz.
        self.x.has["fetchCurrencies"] = False
