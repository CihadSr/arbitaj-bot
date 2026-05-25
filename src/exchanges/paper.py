import time
import uuid
from typing import Optional

from .base import ExchangeClient, OrderBookSnapshot, OrderResult


class PaperWrapper(ExchangeClient):
    """Gerçek borsayı sarmalar, fiyat/bakiye okumayı oradan yapar; emir göndermez,
    orderbook üzerinden simülasyon yapar ve sahte bakiye günceller."""

    def __init__(self, real: ExchangeClient, initial_balances: dict[str, float]):
        self.real = real
        self.name = f"paper-{real.name}"
        self._bal = {k.upper(): float(v) for k, v in initial_balances.items()}

    def load_market(self, pair: str) -> dict:
        return self.real.load_market(pair)

    def fetch_orderbook(self, pair: str, depth: int = 20) -> OrderBookSnapshot:
        return self.real.fetch_orderbook(pair, depth)

    def fetch_balance(self) -> dict[str, float]:
        return dict(self._bal)

    def reseed(self, balances: dict[str, float]) -> None:
        """Paper bakiyesini yeniden ayarla (parite değişimi / gerçek bakiyeden seed için)."""
        self._bal = {k.upper(): float(v) for k, v in balances.items()}

    def fetch_real_balance(self) -> dict[str, float]:
        """Sarmalanan gerçek borsadan bakiye (gerçek key varsa). Hata olursa boş."""
        try:
            return self.real.fetch_balance()
        except Exception:
            return {}

    def market_sell(self, pair: str, amount: float) -> OrderResult:
        ob = self.fetch_orderbook(pair, depth=50)
        avg, filled = _walk_book(ob.bids, amount)
        cost = avg * filled
        info = self.load_market(pair)
        base = info["base"].upper()
        quote = info["quote"].upper()
        self._bal[base] = max(0.0, self._bal.get(base, 0.0) - filled)
        self._bal[quote] = self._bal.get(quote, 0.0) + cost
        return OrderResult(
            id=f"paper-{uuid.uuid4().hex[:10]}",
            status="closed",
            filled_amount=filled,
            avg_price=avg,
            cost=cost,
            fee_usdt=0.0,
            raw={"paper": True, "ts": int(time.time() * 1000)},
        )

    def market_buy_quote(self, pair: str, quote_amount: float, ref_price: Optional[float] = None) -> OrderResult:
        ob = self.fetch_orderbook(pair, depth=50)
        avg, filled = _walk_book_by_quote(ob.asks, quote_amount)
        info = self.load_market(pair)
        base = info["base"].upper()
        quote = info["quote"].upper()
        actual_cost = avg * filled
        self._bal[quote] = max(0.0, self._bal.get(quote, 0.0) - actual_cost)
        self._bal[base] = self._bal.get(base, 0.0) + filled
        return OrderResult(
            id=f"paper-{uuid.uuid4().hex[:10]}",
            status="closed",
            filled_amount=filled,
            avg_price=avg,
            cost=actual_cost,
            fee_usdt=0.0,
            raw={"paper": True, "ts": int(time.time() * 1000)},
        )

    def fetch_order(self, order_id: str, pair: str) -> OrderResult:
        raise NotImplementedError("paper modunda fetch_order yok")


def _walk_book(levels: list[tuple[float, float]], amount: float) -> tuple[float, float]:
    remaining = amount
    cost = 0.0
    filled = 0.0
    for price, size in levels:
        take = min(remaining, size)
        cost += take * price
        filled += take
        remaining -= take
        if remaining <= 0:
            break
    if filled == 0:
        return 0.0, 0.0
    return cost / filled, filled


def _walk_book_by_quote(levels: list[tuple[float, float]], quote_amount: float) -> tuple[float, float]:
    remaining_quote = quote_amount
    filled = 0.0
    cost = 0.0
    for price, size in levels:
        level_cost = price * size
        if level_cost >= remaining_quote:
            take = remaining_quote / price
            filled += take
            cost += remaining_quote
            remaining_quote = 0
            break
        else:
            filled += size
            cost += level_cost
            remaining_quote -= level_cost
    if filled == 0:
        return 0.0, 0.0
    return cost / filled, filled
