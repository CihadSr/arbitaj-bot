import argparse
import signal
import sys
from pathlib import Path

import yaml

from src.core.arbitrage import ArbitrageEngine
from src.core.state import StateStore
from src.exchanges.mexc import MexcClient
from src.exchanges.paper import PaperWrapper
from src.exchanges.whitebit import WhiteBitClient
from src.notify.telegram import TelegramNotifier
from src.utils.db import TradeDB
from src.utils.log import get_logger, setup_logging
from src.web.app import build_app


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_exchanges(cfg: dict):
    wb = WhiteBitClient(
        api_key=cfg["exchanges"]["whitebit"]["api_key"],
        api_secret=cfg["exchanges"]["whitebit"]["api_secret"],
    )
    mx = MexcClient(
        api_key=cfg["exchanges"]["mexc"]["api_key"],
        api_secret=cfg["exchanges"]["mexc"]["api_secret"],
    )
    if cfg["trading"].get("paper_trading"):
        # Bakiye olarak gerçek bakiyeyi okuyup paper'a kopyala (yoksa 0)
        try:
            wb_real_bal = wb.fetch_balance()
        except Exception:
            wb_real_bal = {}
        try:
            mx_real_bal = mx.fetch_balance()
        except Exception:
            mx_real_bal = {}
        # paper başlangıç bakiyeleri yoksa GERÇEKÇİ defaults:
        # coin tarafı ≈ alım tutarı kadar coin (müşterinin gerçek senaryosu gibi),
        # böylece "tümünü sat + sabit al" dengeli olur, slipaj/PnL gerçekçi görünür.
        base = cfg["pair"].split("/")[0].upper()
        fixed_buy = float(cfg["trading"].get("fixed_buy_usdt", 100.0))
        try:
            ob = wb.fetch_orderbook(cfg["pair"], depth=1)
            ref_price = ob.best_ask or ob.best_bid or 1.0
        except Exception:
            ref_price = 1.0
        coin_qty = (fixed_buy * 1.03) / ref_price if ref_price > 0 else fixed_buy
        if not wb_real_bal:
            wb_real_bal = {base: coin_qty, "USDT": 0.0}
        if not mx_real_bal:
            mx_real_bal = {base: 0.0, "USDT": fixed_buy * 1.1}
        return {
            "whitebit": PaperWrapper(wb, wb_real_bal),
            "mexc": PaperWrapper(mx, mx_real_bal),
        }
    return {"whitebit": wb, "mexc": mx}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--no-web", action="store_true")
    args = ap.parse_args()

    cfg_path = args.config
    if not Path(cfg_path).exists():
        print(f"Config bulunamadı: {cfg_path}\nÖnce: Copy-Item config.example.yaml config.yaml")
        sys.exit(2)

    cfg = load_config(cfg_path)
    setup_logging(cfg["paths"]["log_file"])
    log = get_logger()
    log.info(f"Config yüklendi: {cfg_path} (paper_trading={cfg['trading'].get('paper_trading')})")

    state = StateStore(cfg["paths"]["state_file"])
    db = TradeDB(cfg["paths"]["trades_db"])
    notifier = TelegramNotifier(
        enabled=cfg["telegram"].get("enabled", False),
        bot_token=cfg["telegram"].get("bot_token", ""),
        chat_id=str(cfg["telegram"].get("chat_id", "")),
    )
    exchanges = build_exchanges(cfg)
    engine = ArbitrageEngine(cfg, exchanges, state, db, notifier)

    # Pariteyi yükle, sanity check
    pair = cfg["pair"]
    for name, ex in exchanges.items():
        info = ex.load_market(pair)
        log.info(f"{name}: {pair} OK (min_amount={info.get('min_amount')}, min_cost={info.get('min_cost')})")

    # Sinyal yakala
    def shutdown(*_):
        log.info("Kapanış sinyali → bot durduruluyor")
        engine.stop()
        sys.exit(0)
    signal.signal(signal.SIGINT, shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, shutdown)

    if args.no_web:
        engine.initialize()
        engine.start()
        # ana thread'i diri tut
        engine._thread.join()
        return

    app = build_app(engine, state, db, cfg, cfg_path)
    log.info(f"Web paneli: http://{cfg['web']['host']}:{cfg['web']['port']}  (user={cfg['web']['username']})")
    # Flask development server; tek thread bot ayrı thread çalışıyor
    app.run(host=cfg["web"]["host"], port=cfg["web"]["port"], debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
