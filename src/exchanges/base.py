from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class OrderBookSnapshot:
    bids: list[tuple[float, float]]
    asks: list[tuple[float, float]]
    ts_ms: int

    @property
    def best_bid(self) -> float:
        return self.bids[0][0] if self.bids else 0.0

    @property
    def best_ask(self) -> float:
        return self.asks[0][0] if self.asks else 0.0


@dataclass
class OrderResult:
    id: str
    status: str
    filled_amount: float
    avg_price: float
    cost: float
    fee_usdt: float
    raw: dict


class ExchangeClient(ABC):
    name: str

    @abstractmethod
    def load_market(self, pair: str) -> dict:
        """Pariteyi yükle, min_notional / amount_precision / price_precision döndür."""

    @abstractmethod
    def fetch_orderbook(self, pair: str, depth: int = 20) -> OrderBookSnapshot:
        ...

    @abstractmethod
    def fetch_balance(self) -> dict[str, float]:
        """{currency: free_amount}"""

    @abstractmethod
    def market_sell(self, pair: str, amount: float) -> OrderResult:
        """Coin miktarı kadar market satış."""

    @abstractmethod
    def market_buy_quote(self, pair: str, quote_amount: float, ref_price: Optional[float] = None) -> OrderResult:
        """USDT (quote) cinsinden market alım. Borsa quoteOrderQty desteklemiyorsa
        ref_price üzerinden amount hesaplanır."""

    @abstractmethod
    def fetch_order(self, order_id: str, pair: str) -> OrderResult:
        ...
