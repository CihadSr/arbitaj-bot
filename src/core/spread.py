from dataclasses import dataclass


@dataclass
class SpreadCalc:
    sell_price: float       # coin tarafı best bid (veya simüle ort.)
    buy_price: float        # para tarafı best ask (veya simüle ort.)
    sell_fee: float         # 0.001 = %0.1
    buy_fee: float

    @property
    def net_sell(self) -> float:
        return self.sell_price * (1 - self.sell_fee)

    @property
    def net_buy(self) -> float:
        return self.buy_price * (1 + self.buy_fee)

    @property
    def spread_pct(self) -> float:
        if self.net_buy <= 0:
            return 0.0
        return (self.net_sell / self.net_buy - 1) * 100


def simulate_sell_avg(bids: list[tuple[float, float]], amount: float) -> tuple[float, float]:
    """bids: (price, size) — coin amount kadar sat. Döner: (avg_price, filled)."""
    remaining = amount
    cost = 0.0
    filled = 0.0
    for price, size in bids:
        take = min(remaining, size)
        cost += take * price
        filled += take
        remaining -= take
        if remaining <= 0:
            break
    if filled == 0:
        return 0.0, 0.0
    return cost / filled, filled


def simulate_buy_by_quote(asks: list[tuple[float, float]], quote_amount: float) -> tuple[float, float]:
    """asks: (price, size) — quote_amount USDT kadar al. Döner: (avg_price, filled_coin)."""
    remaining_quote = quote_amount
    filled = 0.0
    cost = 0.0
    for price, size in asks:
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


def estimate_net_pnl(
    sell_avg: float,
    sell_amount: float,
    sell_fee: float,
    buy_avg: float,
    buy_quote: float,
    buy_fee: float,
) -> float:
    """Trade'in beklenen net kârı (USDT cinsinden).
    Sat kazancı = sell_avg * sell_amount * (1 - sell_fee)
    Al maliyeti = buy_quote * (1 + buy_fee)
    Net = kazanç - maliyet.
    Not: alımdan gelen coin'in dolar değeri sonraki döngüye kalır.
    Kâr farkı = sat USDT - al USDT (komisyonlar dahil).
    """
    sell_value = sell_avg * sell_amount * (1 - sell_fee)
    buy_cost = buy_quote * (1 + buy_fee)
    return sell_value - buy_cost
