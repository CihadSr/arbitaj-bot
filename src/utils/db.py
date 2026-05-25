import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS trades (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc          TEXT NOT NULL,
    pair            TEXT NOT NULL,
    coin_side       TEXT NOT NULL,
    money_side      TEXT NOT NULL,
    sell_amount     REAL NOT NULL,
    sell_avg_price  REAL NOT NULL,
    sell_value_usdt REAL NOT NULL,
    buy_quote_usdt  REAL NOT NULL,
    buy_avg_price   REAL NOT NULL,
    buy_amount      REAL NOT NULL,
    net_pnl_usdt    REAL NOT NULL,
    spread_pct      REAL NOT NULL,
    sell_order_id   TEXT,
    buy_order_id    TEXT,
    status          TEXT NOT NULL
);
"""


class TradeDB:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = Lock()
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _conn(self):
        conn = sqlite3.connect(self.path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def insert_trade(
        self,
        pair: str,
        coin_side: str,
        money_side: str,
        sell_amount: float,
        sell_avg_price: float,
        sell_value_usdt: float,
        buy_quote_usdt: float,
        buy_avg_price: float,
        buy_amount: float,
        net_pnl_usdt: float,
        spread_pct: float,
        sell_order_id: Optional[str],
        buy_order_id: Optional[str],
        status: str,
    ) -> int:
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._lock, self._conn() as c:
            cur = c.execute(
                """INSERT INTO trades (
                    ts_utc, pair, coin_side, money_side,
                    sell_amount, sell_avg_price, sell_value_usdt,
                    buy_quote_usdt, buy_avg_price, buy_amount,
                    net_pnl_usdt, spread_pct,
                    sell_order_id, buy_order_id, status
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    ts, pair, coin_side, money_side,
                    sell_amount, sell_avg_price, sell_value_usdt,
                    buy_quote_usdt, buy_avg_price, buy_amount,
                    net_pnl_usdt, spread_pct,
                    sell_order_id, buy_order_id, status,
                ),
            )
            return cur.lastrowid

    def recent(self, limit: int = 20) -> list[dict]:
        with self._lock, self._conn() as c:
            rows = c.execute(
                "SELECT * FROM trades ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def total_pnl(self) -> float:
        with self._lock, self._conn() as c:
            row = c.execute(
                "SELECT COALESCE(SUM(net_pnl_usdt), 0) AS total FROM trades WHERE status='ok'"
            ).fetchone()
            return float(row["total"])

    def count_today(self) -> int:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self._lock, self._conn() as c:
            row = c.execute(
                "SELECT COUNT(*) AS n FROM trades WHERE substr(ts_utc,1,10)=?",
                (today,),
            ).fetchone()
            return int(row["n"])

    def stats(self) -> dict:
        """Performans özeti: işlem sayısı, kazanan/kaybeden, kâr ortalaması, en iyi/en kötü."""
        with self._lock, self._conn() as c:
            row = c.execute(
                """
                SELECT
                    COUNT(*)                                            AS n,
                    COALESCE(SUM(net_pnl_usdt), 0)                      AS total,
                    COALESCE(AVG(net_pnl_usdt), 0)                      AS avg,
                    COALESCE(MAX(net_pnl_usdt), 0)                      AS best,
                    COALESCE(MIN(net_pnl_usdt), 0)                      AS worst,
                    COALESCE(SUM(CASE WHEN net_pnl_usdt > 0 THEN 1 ELSE 0 END), 0) AS wins,
                    COALESCE(SUM(CASE WHEN net_pnl_usdt <= 0 THEN 1 ELSE 0 END), 0) AS losses
                FROM trades WHERE status='ok'
                """
            ).fetchone()
            n = int(row["n"])
            wins = int(row["wins"])
            return {
                "trades": n,
                "total_pnl": round(float(row["total"]), 4),
                "avg_pnl": round(float(row["avg"]), 4),
                "best": round(float(row["best"]), 4),
                "worst": round(float(row["worst"]), 4),
                "wins": wins,
                "losses": int(row["losses"]),
                "win_rate": round(wins / n * 100, 1) if n else 0.0,
            }
