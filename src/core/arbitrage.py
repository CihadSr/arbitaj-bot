import time
from collections import deque
from datetime import datetime, timezone
from threading import Event, Thread

from ..exchanges.base import ExchangeClient
from ..notify.telegram import TelegramNotifier
from ..utils.db import TradeDB
from ..utils.log import get_logger
from .spread import SpreadCalc, simulate_buy_by_quote, simulate_sell_avg
from .state import StateStore
from .trader import Trader

log = get_logger()

HISTORY_LEN = 600  # ~5 dakika @ 500ms tick


class ArbitrageEngine:
    def __init__(
        self,
        cfg: dict,
        exchanges: dict[str, ExchangeClient],
        state: StateStore,
        db: TradeDB,
        notifier: TelegramNotifier,
    ):
        self.cfg = cfg
        self.exchanges = exchanges
        self.state = state
        self.db = db
        self.notifier = notifier
        self.trader = Trader(exchanges)
        self._stop = Event()
        self._thread: Thread | None = None

        # Live observability (panel için)
        self.spread_history_ts: deque[str] = deque(maxlen=HISTORY_LEN)
        self.spread_history_top: deque[float] = deque(maxlen=HISTORY_LEN)
        self.spread_history_sim: deque[float] = deque(maxlen=HISTORY_LEN)
        self.last_top_spread_pct: float = 0.0
        self.last_sim_spread_pct: float = 0.0
        self.last_prices: dict = {}
        self.last_known_balances: dict[str, dict] = {}
        self.exchange_health: dict[str, dict] = {n: {"ok": None} for n in exchanges}
        self.telegram_last_ok: int | None = None
        self.telegram_last_error: str | None = None
        # "Bot su an ne yapiyor / neden islem yapmiyor" insan-okunur durum
        self.status_reason: str = "Henüz başlatılmadı"

    # ----- lifecycle -----
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        try:
            self._ensure_sides_valid()
        except Exception as e:
            log.warning(f"Taraf doğrulama atlandı: {e}")
        self.state.update(running=True, paused_reason=None)
        self._thread = Thread(target=self._run, daemon=True)
        self._thread.start()

    def _ensure_sides_valid(self) -> None:
        """Başlatmadan önce: coin_side gerçekten coin tutuyor mu? Tutmuyorsa ve
        diğer tarafta coin varsa otomatik düzelt. (Paper restart veya manuel transfer sonrası)."""
        pair = self.cfg["pair"]
        base = pair.split("/")[0].upper()
        self._seed_paper_if_needed(base)
        min_coin = float(self.cfg["trading"].get("min_coin_amount", 0) or 0)
        cs, ms = self.state.state.coin_side, self.state.state.money_side
        if not cs or not ms:
            self.initialize()
            return
        try:
            coin_on_cs = float(self.exchanges[cs].fetch_balance().get(base, 0.0))
        except Exception:
            return
        if coin_on_cs >= min_coin and coin_on_cs > 0:
            return  # coin_side doğru
        try:
            coin_on_ms = float(self.exchanges[ms].fetch_balance().get(base, 0.0))
        except Exception:
            coin_on_ms = 0.0
        if coin_on_ms > coin_on_cs:
            log.info(f"Taraf düzeltme: {cs}'da {base} yok, {ms}'da var → taraflar değiştiriliyor")
            self.state.swap_sides()

    def stop(self) -> None:
        self._stop.set()
        self.state.update(running=False)

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and not self._stop.is_set())

    # ----- balances / sides -----
    def refresh_balances(self) -> dict[str, dict]:
        out = {}
        for name, ex in self.exchanges.items():
            try:
                b = ex.fetch_balance()
                out[name] = {k: round(float(v), 8) for k, v in b.items() if float(v) > 0}
                self.exchange_health[name] = {"ok": True, "ts": int(time.time())}
            except Exception as e:
                out[name] = {"_error": str(e)}
                self.exchange_health[name] = {"ok": False, "ts": int(time.time()), "error": str(e)}
        self.last_known_balances = out
        self.state.update(last_balances=out)
        return out

    def _compute_equity(self, base: str, price: float) -> float:
        """Toplam varlık değeri (USDT cinsinden): her borsada USDT + coin × fiyat.
        Gerçek kâr/zarar bunun değişimiyle ölçülür (envanter erimesi 'kâr' sayılmaz)."""
        total = 0.0
        for ex in self.exchanges.values():
            try:
                b = ex.fetch_balance()
            except Exception:
                continue
            total += float(b.get("USDT", 0.0)) + float(b.get(base, 0.0)) * price
        return total

    def _seed_paper_if_needed(self, base: str) -> None:
        """Paper modda bakiye hazırlığı:
        - Mevcut parite için coin bakiyesi varsa dokunma (simülasyon ilerlemesi korunur).
        - Yoksa: gerçek key çalışıyorsa GERÇEK bakiyeyi oku (müşteri gerçek varlığını görür),
          gerçek bakiye yoksa (demo/keysiz) mevcut parite için sentetik bakiye üret.
        Böylece parite değişince de bot çalışır."""
        paper_exs = {n: ex for n, ex in self.exchanges.items() if hasattr(ex, "reseed")}
        if not paper_exs:
            return  # gerçek mod — dokunma

        min_coin = float(self.cfg["trading"].get("min_coin_amount", 0.0) or 0.0)
        total_coin = sum(float(ex.fetch_balance().get(base, 0.0)) for ex in paper_exs.values())
        if total_coin > min_coin:
            return  # mevcut parite için coin zaten var, paper state korunur

        # Gerçek bakiyeleri dene
        real = {}
        has_real = False
        for name, ex in paper_exs.items():
            b = ex.fetch_real_balance()
            coin = float(b.get(base, 0.0))
            usdt = float(b.get("USDT", 0.0))
            real[name] = (coin, usdt)
            if coin > 0 or usdt > 0:
                has_real = True

        if has_real:
            for name, ex in paper_exs.items():
                coin, usdt = real[name]
                ex.reseed({base: coin, "USDT": usdt})
            log.info(f"Paper: gerçek bakiyelerden seed edildi ({base})")
            return

        # Gerçek bakiye yok → sentetik üret (mevcut parite için)
        fixed_buy = float(self.cfg["trading"].get("fixed_buy_usdt", 100.0))
        try:
            ob = next(iter(paper_exs.values())).fetch_orderbook(self.cfg["pair"], depth=1)
            price = ob.best_ask or ob.best_bid or 1.0
        except Exception:
            price = 1.0
        coin_qty = (fixed_buy * 1.03) / price if price > 0 else fixed_buy
        names = list(paper_exs.keys())
        paper_exs[names[0]].reseed({base: coin_qty, "USDT": 0.0})
        if len(names) > 1:
            paper_exs[names[1]].reseed({base: 0.0, "USDT": fixed_buy * 1.1})
        log.info(f"Paper: {base} için sentetik bakiye üretildi (coin~{coin_qty:.6f} @ {names[0]}, {fixed_buy*1.1:.1f} USDT @ {names[1] if len(names)>1 else '-'})")

    def _detect_initial_sides(self, pair: str) -> tuple[str, str, dict]:
        base = pair.split("/")[0].upper()
        self._seed_paper_if_needed(base)
        balances = self.refresh_balances()
        coin_balances = {n: float(balances[n].get(base, 0.0)) if "_error" not in balances[n] else 0.0
                         for n in self.exchanges}
        coin_side = max(coin_balances, key=coin_balances.get)
        money_side = [n for n in self.exchanges if n != coin_side][0]

        min_coin = self.cfg["trading"].get("min_coin_amount", 0.0)
        if coin_balances[coin_side] < min_coin:
            paper = self.cfg["trading"].get("paper_trading")
            hint = (
                "Paper modda otomatik bakiye üretilmeliydi — API anahtarlarını kontrol edin."
                if paper else
                f"Bir borsaya {base} coin, diğerine USDT yatırın. "
                f"API anahtarının 'okuma' yetkisi açık olmalı. Paper modda test için Ayarlar → Trading → Paper trading'i açın."
            )
            raise RuntimeError(
                f"{base} bakiyesi iki borsada da yok (whitebit={coin_balances.get('whitebit',0)}, "
                f"mexc={coin_balances.get('mexc',0)}). {hint}"
            )
        return coin_side, money_side, balances

    def initialize(self) -> None:
        pair = self.cfg["pair"]
        log.info(f"Init: {pair} için bakiyeler okunuyor")
        coin_side, money_side, balances = self._detect_initial_sides(pair)
        self.state.update(
            pair=pair,
            coin_side=coin_side,
            money_side=money_side,
        )
        self.notifier.send_startup(
            pair=pair,
            threshold=self.cfg["trading"]["min_spread_pct"],
            fixed_buy=self.cfg["trading"]["fixed_buy_usdt"],
            coin_side=coin_side,
            money_side=money_side,
            balances={k: {sym: round(v, 6) for sym, v in b.items() if isinstance(v, (int, float)) and v > 0}
                      for k, b in balances.items() if isinstance(b, dict)},
        )

    # ----- main loop -----
    def _run(self) -> None:
        pair = self.cfg["pair"]
        tick_s = self.cfg["trading"].get("tick_ms", 500) / 1000.0
        max_per_day = self.cfg["risk"].get("max_trades_per_day", 50)
        max_errs = self.cfg["risk"].get("consecutive_error_stop", 3)

        log.info(
            f"Döngü başlıyor: tick={tick_s}s, "
            f"min_spread={self.cfg['trading']['min_spread_pct']}%, "
            f"slip_tol={self.cfg['trading'].get('slippage_tolerance_pct', 0.3)}%, "
            f"fixed_buy={self.cfg['trading']['fixed_buy_usdt']}"
        )

        while not self._stop.is_set():
            try:
                # config canlı güncel — her tick'te taze değerleri oku
                min_spread = float(self.cfg["trading"]["min_spread_pct"])
                slip_tol = float(self.cfg["trading"].get("slippage_tolerance_pct", 0.3))
                fixed_buy = float(self.cfg["trading"]["fixed_buy_usdt"])
                base = pair.split("/")[0].upper()
                self._tick(pair, base, min_spread, slip_tol, fixed_buy, max_per_day, max_errs)
            except Exception as e:
                self.state.state.consecutive_errors += 1
                log.error(f"Döngü hatası: {e}")
                if self.state.state.consecutive_errors >= max_errs:
                    msg = f"Ardışık {max_errs} hata → bot durduruldu. Son: {e}"
                    log.error(msg)
                    self.state.update(running=False, paused_reason=msg)
                    self.notifier.send_critical("Bot durduruldu (hata)", msg)
                    return
            time.sleep(tick_s)

        log.info("Döngü çıkış (stop sinyali)")

    def _tick(
        self,
        pair: str,
        base: str,
        min_spread: float,
        slip_tol: float,
        fixed_buy: float,
        max_per_day: int,
        max_errs: int,
    ) -> None:
        snap = self.state.state
        if snap.paused_reason:
            self.status_reason = f"Duraklatıldı: {snap.paused_reason}"
            return

        # Kâr hedefi / zarar durdurma (stop-loss)
        total_pnl = self.db.total_pnl()
        profit_target = float(self.cfg["risk"].get("profit_target_usdt", 0) or 0)
        stop_loss = float(self.cfg["risk"].get("stop_loss_usdt", 0) or 0)
        if profit_target > 0 and total_pnl >= profit_target:
            msg = f"Kâr hedefine ulaşıldı ({total_pnl:.2f} ≥ {profit_target} USDT) → bot durduruldu"
            log.info(msg)
            self.status_reason = msg
            self.state.update(paused_reason=msg, running=False)
            self.notifier.send_info(f"🎯 {msg}")
            return
        if stop_loss > 0 and total_pnl <= -abs(stop_loss):
            msg = f"Zarar durdurma tetiklendi ({total_pnl:.2f} ≤ -{stop_loss} USDT) → bot durduruldu"
            log.warning(msg)
            self.status_reason = msg
            self.state.update(paused_reason=msg, running=False)
            self.notifier.send_critical("Zarar durdurma", msg)
            return

        today_count = self.db.count_today()
        if today_count >= max_per_day:
            msg = f"Günlük trade limiti ({max_per_day}) doldu → bot pause"
            log.warning(msg)
            self.status_reason = msg
            self.state.update(paused_reason=msg, running=False)
            self.notifier.send_critical("Günlük limit", msg)
            return

        coin_side = snap.coin_side
        money_side = snap.money_side
        if not coin_side or not money_side:
            return
        coin_ex = self.exchanges[coin_side]
        money_ex = self.exchanges[money_side]

        ob_sell = coin_ex.fetch_orderbook(pair, depth=20)
        ob_buy = money_ex.fetch_orderbook(pair, depth=20)
        self.exchange_health[coin_side] = {"ok": True, "ts": int(time.time())}
        self.exchange_health[money_side] = {"ok": True, "ts": int(time.time())}

        if not ob_sell.bids or not ob_buy.asks:
            return

        sell_fee = self.cfg["exchanges"][coin_side]["taker_fee"]
        buy_fee = self.cfg["exchanges"][money_side]["taker_fee"]

        top = SpreadCalc(
            sell_price=ob_sell.best_bid,
            buy_price=ob_buy.best_ask,
            sell_fee=sell_fee,
            buy_fee=buy_fee,
        )
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.last_top_spread_pct = round(top.spread_pct, 4)
        self.last_prices = {
            coin_side: {"best_bid": ob_sell.best_bid, "best_ask": ob_sell.best_ask},
            money_side: {"best_bid": ob_buy.best_bid, "best_ask": ob_buy.best_ask},
        }
        self.state.update(last_spread_pct=self.last_top_spread_pct, last_check_at=now_iso)

        # Coin bakiyesi (sim için)
        try:
            balances_coin = coin_ex.fetch_balance()
        except Exception:
            balances_coin = {}
        coin_amount = float(balances_coin.get(base, 0.0))

        sim_pct = 0.0
        if coin_amount > 0:
            sell_avg, sell_filled = simulate_sell_avg(ob_sell.bids, coin_amount)
            buy_avg, buy_filled = simulate_buy_by_quote(ob_buy.asks, fixed_buy)
            if sell_filled > 0 and buy_filled > 0:
                sim = SpreadCalc(
                    sell_price=sell_avg, buy_price=buy_avg,
                    sell_fee=sell_fee, buy_fee=buy_fee,
                )
                sim_pct = round(sim.spread_pct, 4)
        self.last_sim_spread_pct = sim_pct

        self.spread_history_ts.append(now_iso)
        self.spread_history_top.append(self.last_top_spread_pct)
        self.spread_history_sim.append(sim_pct)

        if top.spread_pct < min_spread:
            self.status_reason = (
                f"Fırsat bekleniyor — anlık fark %{top.spread_pct:.3f}, "
                f"eşik %{min_spread:.2f} altında. (Sat: {coin_side}, Al: {money_side})"
            )
            return

        if coin_amount <= 0:
            self.status_reason = (
                f"Coin tarafında ({coin_side}) {base} bakiyesi yok — işlem yapılamıyor. "
                f"Bakiyeleri kontrol edin."
            )
            log.warning(f"{coin_side} {base} bakiyesi 0; durum tutarsız olabilir")
            return

        if sim_pct < (min_spread - slip_tol):
            self.status_reason = (
                f"Fırsat var (%{top.spread_pct:.3f}) ama slippage yüksek — "
                f"gerçekleşecek fark %{sim_pct:.3f}, atlandı."
            )
            log.info(
                f"Slippage sonrası net spread düşük ({sim_pct:.3f}% < {min_spread - slip_tol:.3f}%) → atla"
            )
            return

        # Gerçek kâr ölçümü için: trade ÖNCESİ toplam varlık değeri (mark-to-market)
        ref_price = (ob_sell.best_bid + ob_sell.best_ask) / 2.0 if ob_sell.best_ask else ob_sell.best_bid
        equity_before = self._compute_equity(base, ref_price)

        # Trade'i yürüt
        result = self.trader.execute_pair(
            pair=pair,
            coin_side=coin_side,
            money_side=money_side,
            sell_amount=coin_amount,
            fixed_buy_usdt=fixed_buy,
            ref_buy_price=ob_buy.best_ask,
            spread_pct=sim_pct,
        )

        if not result.ok:
            self.status_reason = f"Trade hatası: {result.error}"
            self.state.update(running=False, paused_reason=result.error)
            self.notifier.send_critical("Trade hata", result.error or "bilinmeyen")
            return

        # Trade SONRASI varlık değeri — fark = gerçek net kâr (komisyon + envanter dahil)
        equity_after = self._compute_equity(base, ref_price)
        realized_pnl = round(equity_after - equity_before, 6)
        self.status_reason = f"✓ İşlem yapıldı (gerçek net {realized_pnl:+.3f} USDT) — sıradaki fırsat bekleniyor"

        trade_id = self.db.insert_trade(
            pair=pair,
            coin_side=coin_side,
            money_side=money_side,
            sell_amount=result.sell.filled_amount,
            sell_avg_price=result.sell.avg_price,
            sell_value_usdt=result.sell.cost,
            buy_quote_usdt=result.buy.cost,
            buy_avg_price=result.buy.avg_price,
            buy_amount=result.buy.filled_amount,
            net_pnl_usdt=realized_pnl,
            spread_pct=result.spread_pct,
            sell_order_id=result.sell.id,
            buy_order_id=result.buy.id,
            status="ok",
        )
        self.state.swap_sides()
        self.state.update(
            last_trade_at=now_iso,
            consecutive_errors=0,
            total_pnl_usdt=round(self.db.total_pnl(), 4),
            daily_trade_count=self.db.count_today(),
        )
        try:
            self.refresh_balances()
        except Exception:
            pass
        self.notifier.send_trade_ok(
            pair=pair,
            trade_id=trade_id,
            coin_side=coin_side,
            money_side=money_side,
            sell_amount=result.sell.filled_amount,
            sell_avg_price=result.sell.avg_price,
            sell_value=result.sell.cost,
            buy_quote=result.buy.cost,
            buy_avg_price=result.buy.avg_price,
            buy_amount=result.buy.filled_amount,
            net_pnl=realized_pnl,
            spread_pct=result.spread_pct,
        )
