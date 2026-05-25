from ._ccxt_helper import CcxtClient


class WhiteBitClient(CcxtClient):
    name = "whitebit"
    ccxt_id = "whitebit"
    # WhiteBit spot market buy ccxt'de coin amount bekliyor → quote alım için
    # ref_price üzerinden hesaplanır.
    supports_quote_buy = False
