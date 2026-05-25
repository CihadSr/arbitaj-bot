from dataclasses import dataclass
from typing import Optional

from ..exchanges.base import ExchangeClient, OrderResult
from ..utils.log import get_logger

log = get_logger()


@dataclass
class TradeResult:
    ok: bool
    pair: str
    coin_side: str
    money_side: str
    sell: Optional[OrderResult]
    buy: Optional[OrderResult]
    net_pnl_usdt: float
    spread_pct: float
    error: Optional[str] = None


class Trader:
    def __init__(self, exchanges: dict[str, ExchangeClient]):
        self.exchanges = exchanges

    def execute_pair(
        self,
        pair: str,
        coin_side: str,
        money_side: str,
        sell_amount: float,
        fixed_buy_usdt: float,
        ref_buy_price: float,
        spread_pct: float,
    ) -> TradeResult:
        coin_ex = self.exchanges[coin_side]
        money_ex = self.exchanges[money_side]

        log.info(f"TRADE BAŞLA | sat {sell_amount} {pair} @ {coin_side} → al {fixed_buy_usdt} USDT @ {money_side}")

        # 1. bacak: sat
        try:
            sell = coin_ex.market_sell(pair, sell_amount)
        except Exception as e:
            msg = f"SAT bacağı hata ({coin_side}): {e}"
            log.error(msg)
            return TradeResult(
                ok=False, pair=pair, coin_side=coin_side, money_side=money_side,
                sell=None, buy=None, net_pnl_usdt=0.0, spread_pct=spread_pct,
                error=msg,
            )

        if sell.status not in ("closed", "filled"):
            msg = f"SAT emir kapanmadı (status={sell.status}, id={sell.id})"
            log.error(msg)
            return TradeResult(
                ok=False, pair=pair, coin_side=coin_side, money_side=money_side,
                sell=sell, buy=None, net_pnl_usdt=0.0, spread_pct=spread_pct,
                error=msg,
            )

        log.info(f"SAT OK | {sell.filled_amount} @ {sell.avg_price} = {sell.cost:.4f} USDT (id={sell.id})")

        # 2. bacak: al
        try:
            buy = money_ex.market_buy_quote(pair, fixed_buy_usdt, ref_price=ref_buy_price)
        except Exception as e:
            msg = (
                f"AL bacağı hata ({money_side}): {e}\n"
                f"DİKKAT: SAT bacağı başarılı (id={sell.id}, {sell.cost:.4f} USDT). "
                f"Manuel müdahale gerekli."
            )
            log.error(msg)
            return TradeResult(
                ok=False, pair=pair, coin_side=coin_side, money_side=money_side,
                sell=sell, buy=None, net_pnl_usdt=0.0, spread_pct=spread_pct,
                error=msg,
            )

        if buy.status not in ("closed", "filled"):
            msg = (
                f"AL emir kapanmadı (status={buy.status}, id={buy.id})\n"
                f"SAT başarılı (id={sell.id}, {sell.cost:.4f} USDT). Manuel kontrol şart."
            )
            log.error(msg)
            return TradeResult(
                ok=False, pair=pair, coin_side=coin_side, money_side=money_side,
                sell=sell, buy=buy, net_pnl_usdt=0.0, spread_pct=spread_pct,
                error=msg,
            )

        # NOT: Bu sadece ham USDT akış farkı (tüm sat - sabit al). Gerçek kâr DEĞİL —
        # gerçek net kâr engine'de mark-to-market varlık değişimiyle ölçülür (envanter + komisyon dahil).
        gross_flow = sell.cost - buy.cost
        log.info(f"AL OK  | {buy.filled_amount} @ {buy.avg_price} = {buy.cost:.4f} USDT (id={buy.id})")
        log.info(f"Ham USDT akış farkı: {gross_flow:+.4f} (gerçek kâr engine'de hesaplanır)")

        return TradeResult(
            ok=True, pair=pair, coin_side=coin_side, money_side=money_side,
            sell=sell, buy=buy, net_pnl_usdt=gross_flow, spread_pct=spread_pct,
            error=None,
        )
