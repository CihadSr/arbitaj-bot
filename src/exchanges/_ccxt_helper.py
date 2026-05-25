from typing import Optional

import ccxt

from .base import ExchangeClient, OrderBookSnapshot, OrderResult


def _parse_order(o: dict) -> OrderResult:
    filled = float(o.get("filled") or 0)
    avg = float(o.get("average") or o.get("price") or 0)
    cost = float(o.get("cost") or (filled * avg))
    fee = 0.0
    f = o.get("fee") or {}
    if isinstance(f, dict) and f.get("cost") is not None:
        fee = float(f["cost"])
    elif o.get("fees"):
        for ff in o["fees"]:
            if isinstance(ff, dict) and ff.get("cost") is not None:
                fee += float(ff["cost"])
    return OrderResult(
        id=str(o.get("id") or ""),
        status=str(o.get("status") or "unknown"),
        filled_amount=filled,
        avg_price=avg,
        cost=cost,
        fee_usdt=fee,
        raw=o,
    )


class CcxtClient(ExchangeClient):
    """Common ccxt-backed implementation. Subclasses set ccxt id + name."""

    ccxt_id: str = ""
    supports_quote_buy: bool = False  # quoteOrderQty doğrudan destekleniyorsa True

    def __init__(self, api_key: str, api_secret: str):
        klass = getattr(ccxt, self.ccxt_id)
        self.x = klass({
            "apiKey": api_key,
            "secret": api_secret,
            "enableRateLimit": True,
            "timeout": 15000,
            "options": {"defaultType": "spot"},
        })
        self._market_cache: dict[str, dict] = {}

    def load_market(self, pair: str) -> dict:
        if pair in self._market_cache:
            return self._market_cache[pair]
        markets = self.x.load_markets()
        if pair not in markets:
            raise ValueError(f"{self.name}: {pair} parite yok")
        m = markets[pair]
        info = {
            "amount_precision": m.get("precision", {}).get("amount"),
            "price_precision": m.get("precision", {}).get("price"),
            "min_amount": (m.get("limits", {}).get("amount") or {}).get("min"),
            "min_cost": (m.get("limits", {}).get("cost") or {}).get("min"),
            "base": m.get("base"),
            "quote": m.get("quote"),
            "raw": m,
        }
        self._market_cache[pair] = info
        return info

    def fetch_orderbook(self, pair: str, depth: int = 20) -> OrderBookSnapshot:
        ob = self.x.fetch_order_book(pair, limit=depth)
        bids = [(float(p), float(a)) for p, a in ob.get("bids", [])]
        asks = [(float(p), float(a)) for p, a in ob.get("asks", [])]
        return OrderBookSnapshot(bids=bids, asks=asks, ts_ms=int(ob.get("timestamp") or 0))

    def fetch_balance(self) -> dict[str, float]:
        b = self.x.fetch_balance()
        free = b.get("free") or {}
        return {k.upper(): float(v or 0) for k, v in free.items()}

    def market_sell(self, pair: str, amount: float) -> OrderResult:
        info = self.load_market(pair)
        prec = info["amount_precision"]
        amount = self._floor_amount(amount, prec)
        if info.get("min_amount") and amount < info["min_amount"]:
            raise ValueError(f"{self.name}: sat miktarı min_amount altında ({amount} < {info['min_amount']})")
        order = self.x.create_order(pair, "market", "sell", amount)
        return _parse_order(order)

    def market_buy_quote(self, pair: str, quote_amount: float, ref_price: Optional[float] = None) -> OrderResult:
        info = self.load_market(pair)
        if info.get("min_cost") and quote_amount < info["min_cost"]:
            raise ValueError(f"{self.name}: al tutarı min_cost altında ({quote_amount} < {info['min_cost']})")
        if self.supports_quote_buy:
            order = self.x.create_market_buy_order_with_cost(pair, quote_amount)
        else:
            if not ref_price or ref_price <= 0:
                raise ValueError(f"{self.name}: quoteOrderQty desteklemiyor, ref_price gerekli")
            amount = quote_amount / ref_price
            amount = self._floor_amount(amount, info["amount_precision"])
            if info.get("min_amount") and amount < info["min_amount"]:
                raise ValueError(f"{self.name}: hesaplanan amount min_amount altında")
            order = self.x.create_order(pair, "market", "buy", amount)
        return _parse_order(order)

    def fetch_order(self, order_id: str, pair: str) -> OrderResult:
        o = self.x.fetch_order(order_id, pair)
        return _parse_order(o)

    @staticmethod
    def _floor_amount(amount: float, precision) -> float:
        if precision is None:
            return amount
        if isinstance(precision, int):
            factor = 10 ** precision
            return int(amount * factor) / factor
        try:
            p = float(precision)
            if p > 0:
                return int(amount / p) * p
        except (TypeError, ValueError):
            pass
        return amount
