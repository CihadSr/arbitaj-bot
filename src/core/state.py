import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import Lock
from typing import Optional


@dataclass
class BotState:
    pair: str = ""
    coin_side: str = ""
    money_side: str = ""
    running: bool = False
    paused_reason: Optional[str] = None
    last_trade_at: Optional[str] = None
    daily_trade_count: int = 0
    consecutive_errors: int = 0
    total_pnl_usdt: float = 0.0
    last_spread_pct: float = 0.0
    last_check_at: Optional[str] = None
    last_balances: dict = field(default_factory=dict)


class StateStore:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = Lock()
        self.state = self._load()

    def _load(self) -> BotState:
        p = Path(self.path)
        if not p.exists():
            return BotState()
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return BotState(**{k: data.get(k) for k in BotState.__dataclass_fields__ if k in data})
        except Exception:
            return BotState()

    def save(self) -> None:
        with self._lock:
            Path(self.path).write_text(
                json.dumps(asdict(self.state), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

    def update(self, **fields) -> None:
        with self._lock:
            for k, v in fields.items():
                if hasattr(self.state, k):
                    setattr(self.state, k, v)
            Path(self.path).write_text(
                json.dumps(asdict(self.state), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

    def swap_sides(self) -> None:
        with self._lock:
            self.state.coin_side, self.state.money_side = (
                self.state.money_side,
                self.state.coin_side,
            )
            Path(self.path).write_text(
                json.dumps(asdict(self.state), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

    def snapshot(self) -> dict:
        with self._lock:
            return asdict(self.state)
