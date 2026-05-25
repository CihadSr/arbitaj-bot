from threading import Thread
from typing import Optional

import requests

from ..utils.log import get_logger

log = get_logger()


class TelegramNotifier:
    def __init__(self, enabled: bool, bot_token: str, chat_id: str):
        self.enabled = enabled and bool(bot_token) and bool(chat_id)
        self.bot_token = bot_token
        self.chat_id = chat_id

    def send(self, text: str, async_send: bool = True) -> None:
        if not self.enabled:
            return
        if async_send:
            Thread(target=self._send_sync, args=(text,), daemon=True).start()
        else:
            self._send_sync(text)

    def _send_sync(self, text: str) -> None:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        try:
            r = requests.post(
                url,
                json={
                    "chat_id": self.chat_id,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                timeout=10,
            )
            if not r.ok:
                log.warning(f"Telegram gönderilemedi: {r.status_code} {r.text[:200]}")
        except Exception as e:
            log.warning(f"Telegram exception: {e}")

    def send_startup(self, pair: str, threshold: float, fixed_buy: float, coin_side: str, money_side: str, balances: dict) -> None:
        text = (
            "<b>BAŞLATILDI</b>\n"
            f"Pair: <code>{pair}</code>  •  Eşik: <code>{threshold:.2f}%</code>  •  Alım: <code>{fixed_buy} USDT</code>\n"
            f"Coin tarafı: <b>{coin_side}</b>  •  Para tarafı: <b>{money_side}</b>\n"
            f"Bakiyeler: <code>{balances}</code>"
        )
        self.send(text)

    def send_trade_ok(
        self,
        pair: str,
        trade_id: int,
        coin_side: str,
        money_side: str,
        sell_amount: float,
        sell_avg_price: float,
        sell_value: float,
        buy_quote: float,
        buy_avg_price: float,
        buy_amount: float,
        net_pnl: float,
        spread_pct: float,
    ) -> None:
        text = (
            f"<b>TRADE OK</b>  •  #{trade_id}\n"
            f"<code>{pair}</code>\n"
            f"Sat ({coin_side}): {sell_amount:.6f} @ {sell_avg_price:.8f} → {sell_value:.4f} USDT\n"
            f"Al  ({money_side}): {buy_quote:.4f} USDT @ {buy_avg_price:.8f} → {buy_amount:.6f}\n"
            f"Net kâr: <b>{net_pnl:+.4f} USDT</b>  •  Spread net: <code>{spread_pct:.3f}%</code>"
        )
        self.send(text)

    def send_critical(self, title: str, body: str) -> None:
        text = f"<b>KRİTİK: {title}</b>\n{body}"
        self.send(text)

    def send_info(self, body: str) -> None:
        self.send(body)
