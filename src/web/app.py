import csv
import io
import os
import secrets
import subprocess
import time
from pathlib import Path
from threading import Lock, Thread

import yaml
from flask import (
    Flask, jsonify, redirect, render_template, request,
    session, url_for, Response,
)

from ..utils.log import get_logger

log = get_logger()


# ---------- Windows başlangıçta otomatik başlatma (Startup klasörü kısayolu) ----------
def _startup_lnk_path() -> Path:
    startup = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    return startup / "Arbitaj Bot.lnk"


def _autostart_status() -> bool:
    return _startup_lnk_path().exists()


def _autostart_set(enabled: bool) -> None:
    lnk = _startup_lnk_path()
    if enabled:
        lnk.parent.mkdir(parents=True, exist_ok=True)
        bat = str(Path("start-bot.bat").resolve())
        wd = str(Path.cwd())
        ps = (
            f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
            f"$s.TargetPath='{bat}';$s.WorkingDirectory='{wd}';"
            f"$s.WindowStyle=7;$s.Description='Arbitaj Bot otomatik baslat';$s.Save()"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    else:
        if lnk.exists():
            lnk.unlink()


# Risk profilleri — müşteri tek tıkla seçer. Değerler eşik/slippage/tutar/günlük limit'i ayarlar.
RISK_PRESETS = {
    "safe":       {"min_spread_pct": 1.0, "slippage_tolerance_pct": 0.15, "fixed_buy_usdt": 50.0,  "max_trades_per_day": 20},
    "balanced":   {"min_spread_pct": 0.6, "slippage_tolerance_pct": 0.30, "fixed_buy_usdt": 100.0, "max_trades_per_day": 50},
    "aggressive": {"min_spread_pct": 0.3, "slippage_tolerance_pct": 0.60, "fixed_buy_usdt": 200.0, "max_trades_per_day": 100},
}


def _read_version() -> str:
    try:
        return Path("VERSION").read_text(encoding="utf-8").strip()
    except Exception:
        return "?"


def _is_first_run(cfg: dict) -> bool:
    """Config'te gerçek API anahtarı yok mu? (placeholder/empty)"""
    def looks_placeholder(v):
        if not v: return True
        s = str(v).strip()
        if not s: return True
        if s.upper().startswith("YOUR_"): return True
        return False
    ex = cfg.get("exchanges", {})
    for name in ("whitebit", "mexc"):
        e = ex.get(name, {})
        if looks_placeholder(e.get("api_key")) or looks_placeholder(e.get("api_secret")):
            return True
    return False


def _load_log_tail(path: str, n: int = 200, level_filter: str | None = None) -> list[str]:
    p = Path(path)
    if not p.exists():
        return []
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []
    if level_filter:
        lf = level_filter.upper()
        lines = [ln for ln in lines if f" {lf} " in ln or f"| {lf} " in ln or f"<{lf.lower()}>" in ln.lower()]
    return lines[-n:]


def build_app(engine, state_store, db, cfg, cfg_path: str) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).parent / "templates"),
        static_folder=str(Path(__file__).parent / "static"),
    )
    app.secret_key = cfg["web"].get("secret_key") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.permanent_session_lifetime = 7 * 24 * 3600

    # -------- helpers --------
    def _is_logged_in() -> bool:
        return session.get("user") == cfg["web"]["username"]

    def _require_login():
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "unauthorized"}), 401
        return redirect(url_for("login_page", next=request.path))

    @app.before_request
    def gate():
        # static + login serbest
        if request.endpoint in ("login_page", "login_submit", "static"):
            return None
        if request.path == "/healthz":
            return None
        if not _is_logged_in():
            return _require_login()
        return None

    # -------- auth --------
    @app.route("/login", methods=["GET"])
    def login_page():
        if _is_logged_in():
            return redirect("/")
        return render_template("login.html", error=None, next=request.args.get("next", "/"))

    @app.route("/login", methods=["POST"])
    def login_submit():
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        nxt = request.form.get("next") or "/"
        if username == cfg["web"]["username"] and password == cfg["web"]["password"]:
            session.permanent = True
            session["user"] = username
            log.info(f"Login OK: {username}")
            return redirect(nxt if nxt.startswith("/") else "/")
        log.warning(f"Login fail: {username}")
        return render_template("login.html", error="Kullanıcı adı veya şifre hatalı.", next=nxt), 401

    @app.route("/logout", methods=["POST", "GET"])
    def logout():
        session.clear()
        return redirect(url_for("login_page"))

    # -------- page --------
    @app.route("/")
    def index():
        if _is_first_run(cfg) and not session.get("wizard_skipped"):
            return redirect(url_for("setup_wizard"))
        return render_template("dashboard.html", username=session.get("user", ""))

    @app.route("/setup")
    def setup_wizard():
        return render_template("wizard.html", username=session.get("user", ""))

    @app.route("/api/wizard/skip", methods=["POST"])
    def wizard_skip():
        session["wizard_skipped"] = True
        return jsonify({"ok": True})

    @app.route("/api/wizard/state")
    def wizard_state():
        return jsonify({
            "first_run": _is_first_run(cfg),
            "pair": cfg.get("pair"),
            "whitebit_set": bool(cfg.get("exchanges", {}).get("whitebit", {}).get("api_key") and not str(cfg["exchanges"]["whitebit"]["api_key"]).upper().startswith("YOUR_")),
            "mexc_set": bool(cfg.get("exchanges", {}).get("mexc", {}).get("api_key") and not str(cfg["exchanges"]["mexc"]["api_key"]).upper().startswith("YOUR_")),
            "telegram_enabled": bool(cfg.get("telegram", {}).get("enabled")),
            "telegram_set": bool(cfg.get("telegram", {}).get("bot_token") and not str(cfg["telegram"]["bot_token"]).upper().startswith("YOUR_")),
        })

    @app.route("/healthz")
    def healthz():
        return jsonify({"ok": True})

    # -------- api: status --------
    @app.route("/api/status")
    def api_status():
        snap = state_store.snapshot()
        return jsonify({
            "state": snap,
            "running": engine.is_running(),
            "config": _redacted_config(cfg),
            "totals": {
                "pnl_usdt": db.total_pnl(),
                "today_count": db.count_today(),
            },
            "stats": db.stats(),
            "version": _read_version(),
            "engine": {
                "status_reason": engine.status_reason,
                "last_top_spread_pct": engine.last_top_spread_pct,
                "last_sim_spread_pct": engine.last_sim_spread_pct,
                "last_prices": engine.last_prices,
                "balances": engine.last_known_balances,
                "exchange_health": engine.exchange_health,
                "telegram_health": {
                    "enabled": engine.notifier.enabled,
                    "last_ok": engine.telegram_last_ok,
                    "last_error": engine.telegram_last_error,
                },
            },
            "recent_trades": db.recent(5),
        })

    @app.route("/api/spread-history")
    def api_spread_history():
        return jsonify({
            "ts": list(engine.spread_history_ts),
            "top": list(engine.spread_history_top),
            "sim": list(engine.spread_history_sim),
        })

    @app.route("/api/pnl-history")
    def api_pnl_history():
        rows = db.recent(500)
        rows = list(reversed(rows))
        cum = 0.0
        ts, cums = [], []
        for r in rows:
            cum += float(r.get("net_pnl_usdt") or 0)
            ts.append(r["ts_utc"])
            cums.append(round(cum, 4))
        return jsonify({"ts": ts, "cum_pnl": cums})

    @app.route("/api/stats")
    def api_stats():
        return jsonify(db.stats())

    @app.route("/api/update/check")
    def api_update_check():
        from ..core import updater
        url = cfg.get("update", {}).get("check_url", "")
        return jsonify(updater.check_update(url))

    @app.route("/api/update/apply", methods=["POST"])
    def api_update_apply():
        from ..core import updater
        info = updater.check_update(cfg.get("update", {}).get("check_url", ""))
        if not info.get("available"):
            return jsonify({"ok": False, "error": "Güncel sürümdesiniz veya güncelleme yok."}), 400
        try:
            updater.stage_update(info["url"])
        except Exception as e:
            log.error(f"Güncelleme indirme hatası: {e}")
            return jsonify({"ok": False, "error": str(e)}), 500

        # Yanıtı gönderdikten ~1.5 sn sonra 42 koduyla çık → start-bot.bat staged dosyaları
        # uygular ve botu yeniden başlatır.
        def _exit_for_update():
            time.sleep(1.5)
            log.info("Güncelleme için 42 koduyla çıkılıyor (watchdog uygulayacak)")
            os._exit(42)
        Thread(target=_exit_for_update, daemon=True).start()
        return jsonify({"ok": True, "message": f"Güncelleme indirildi (v{info['remote']}), bot yeniden başlatılıyor…"})

    @app.route("/api/common-pairs")
    def api_common_pairs():
        """Iki borsada da listeli USDT pariteleri (parite secici icin)."""
        try:
            sets = []
            for ex in engine.exchanges.values():
                real = getattr(ex, "real", ex)  # paper wrapper'i ac
                markets = real.x.load_markets()
                sets.append({s for s in markets if s.endswith("/USDT")})
            common = sorted(set.intersection(*sets)) if sets else []
            return jsonify({"ok": True, "pairs": common, "count": len(common)})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e), "pairs": []}), 500

    @app.route("/api/autostart")
    def api_autostart_get():
        return jsonify({"enabled": _autostart_status()})

    @app.route("/api/autostart", methods=["POST"])
    def api_autostart_set():
        body = request.get_json(force=True, silent=True) or {}
        want = bool(body.get("enabled"))
        try:
            _autostart_set(want)
            return jsonify({"ok": True, "enabled": _autostart_status()})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/risk-preset", methods=["POST"])
    def api_risk_preset():
        body = request.get_json(force=True, silent=True) or {}
        name = body.get("preset")
        if name not in RISK_PRESETS:
            return jsonify({"ok": False, "error": "bilinmeyen profil"}), 400
        p = RISK_PRESETS[name]
        cfg.setdefault("trading", {})
        cfg.setdefault("risk", {})
        cfg["trading"]["min_spread_pct"] = p["min_spread_pct"]
        cfg["trading"]["slippage_tolerance_pct"] = p["slippage_tolerance_pct"]
        cfg["trading"]["fixed_buy_usdt"] = p["fixed_buy_usdt"]
        cfg["risk"]["max_trades_per_day"] = p["max_trades_per_day"]
        Path(cfg_path).write_text(
            yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8"
        )
        log.info(f"Risk profili uygulandi: {name} -> {p}")
        return jsonify({"ok": True, "preset": name, "applied": p})

    @app.route("/api/balances")
    def api_balances():
        try:
            engine.refresh_balances()
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500
        return jsonify({"ok": True, "balances": engine.last_known_balances})

    # -------- api: control --------
    @app.route("/api/start", methods=["POST"])
    def api_start():
        try:
            if not state_store.state.coin_side:
                engine.initialize()
            state_store.update(paused_reason=None)
            engine.start()
            return jsonify({"ok": True, "running": engine.is_running()})
        except Exception as e:
            log.error(f"start hata: {e}")
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/stop", methods=["POST"])
    def api_stop():
        engine.stop()
        return jsonify({"ok": True, "running": engine.is_running()})

    @app.route("/api/resume", methods=["POST"])
    def api_resume():
        state_store.update(paused_reason=None, consecutive_errors=0)
        try:
            engine.start()
            return jsonify({"ok": True, "running": engine.is_running()})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/reinitialize", methods=["POST"])
    def api_reinit():
        try:
            engine.initialize()
            return jsonify({"ok": True})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/swap-sides", methods=["POST"])
    def api_swap():
        state_store.swap_sides()
        return jsonify({"ok": True, "state": state_store.snapshot()})

    # -------- api: config --------
    @app.route("/api/config")
    def api_config_get():
        return jsonify(_redacted_config(cfg))

    @app.route("/api/config", methods=["POST"])
    def api_config_set():
        body = request.get_json(force=True, silent=True) or {}
        changed = _apply_config(cfg, body)
        # disk'e yaz
        Path(cfg_path).write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        log.info(f"Config güncellendi: keys={list(changed.keys())}")
        # bazı değişikliklerde engine'i bilgilendir
        if "telegram" in changed:
            engine.notifier.enabled = bool(cfg["telegram"].get("enabled"))
            engine.notifier.bot_token = cfg["telegram"].get("bot_token", "")
            engine.notifier.chat_id = str(cfg["telegram"].get("chat_id", ""))
        return jsonify({"ok": True, "changed": list(changed.keys())})

    # -------- api: tests --------
    @app.route("/api/test/exchange/<name>", methods=["POST"])
    def api_test_exchange(name: str):
        if name not in engine.exchanges:
            return jsonify({"ok": False, "error": "unknown exchange"}), 404
        ex = engine.exchanges[name]
        try:
            info = ex.load_market(cfg["pair"])
            ob = ex.fetch_orderbook(cfg["pair"], depth=5)
            try:
                bal = ex.fetch_balance()
            except Exception as be:
                bal = {"_error": str(be)}
            engine.exchange_health[name] = {"ok": True, "ts": int(time.time())}
            return jsonify({
                "ok": True,
                "market": info,
                "best_bid": ob.best_bid,
                "best_ask": ob.best_ask,
                "balance": bal,
            })
        except Exception as e:
            engine.exchange_health[name] = {"ok": False, "ts": int(time.time()), "error": str(e)}
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/test/telegram", methods=["POST"])
    def api_test_telegram():
        try:
            engine.notifier.send("<b>Test mesajı</b> — Arbitaj Bot panelinden gönderildi.", async_send=False)
            engine.telegram_last_ok = int(time.time())
            engine.telegram_last_error = None
            return jsonify({"ok": True})
        except Exception as e:
            engine.telegram_last_error = str(e)
            return jsonify({"ok": False, "error": str(e)}), 500

    # -------- api: trades --------
    @app.route("/api/trades")
    def api_trades():
        limit = min(int(request.args.get("limit", 50)), 500)
        rows = db.recent(limit)
        status = request.args.get("status")
        if status:
            rows = [r for r in rows if r.get("status") == status]
        return jsonify({"trades": rows})

    @app.route("/api/trades.csv")
    def api_trades_csv():
        rows = db.recent(5000)
        buf = io.StringIO()
        if rows:
            writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        return Response(
            buf.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=trades.csv"},
        )

    # -------- api: logs --------
    @app.route("/api/logs")
    def api_logs():
        n = min(int(request.args.get("n", 200)), 2000)
        level = request.args.get("level")
        lines = _load_log_tail(cfg["paths"]["log_file"], n=n, level_filter=level)
        return jsonify({"lines": lines})

    return app


def _redacted_config(cfg: dict) -> dict:
    out = yaml.safe_load(yaml.safe_dump(cfg))  # deep copy
    for ex in out.get("exchanges", {}).values():
        if ex.get("api_secret"):
            ex["api_secret"] = "***"
        if ex.get("api_key"):
            k = ex["api_key"]
            ex["api_key"] = (k[:4] + "…" + k[-4:]) if len(k) > 10 else "***"
    if out.get("telegram", {}).get("bot_token"):
        t = out["telegram"]["bot_token"]
        out["telegram"]["bot_token"] = (t[:6] + "…" + t[-4:]) if len(t) > 12 else "***"
    if out.get("web", {}).get("password"):
        out["web"]["password"] = "***"
    if out.get("web", {}).get("secret_key"):
        out["web"]["secret_key"] = "***"
    return out


_APPLY_LOCK = Lock()


def _apply_config(cfg: dict, body: dict) -> dict:
    """Body bölümler halinde gelir: {trading: {...}, risk: {...}, exchanges: {whitebit: {...}, mexc: {...}},
    telegram: {...}, web: {...}, pair: '...' }
    Maskelenmiş değerler ("***", "abcd…wxyz") geldiğinde değişiklik yapmaz."""
    changed = {}
    with _APPLY_LOCK:
        if "pair" in body and isinstance(body["pair"], str) and body["pair"].strip():
            cfg["pair"] = body["pair"].strip().upper().replace("-", "/")
            changed["pair"] = cfg["pair"]

        if "trading" in body and isinstance(body["trading"], dict):
            t = cfg.setdefault("trading", {})
            for k in ("min_spread_pct", "fixed_buy_usdt", "slippage_tolerance_pct", "min_coin_amount"):
                if k in body["trading"]:
                    try:
                        t[k] = float(body["trading"][k])
                    except (TypeError, ValueError):
                        pass
            if "tick_ms" in body["trading"]:
                try:
                    t["tick_ms"] = int(body["trading"]["tick_ms"])
                except (TypeError, ValueError):
                    pass
            if "paper_trading" in body["trading"]:
                t["paper_trading"] = bool(body["trading"]["paper_trading"])
            changed["trading"] = True

        if "risk" in body and isinstance(body["risk"], dict):
            r = cfg.setdefault("risk", {})
            for k in ("max_trades_per_day", "consecutive_error_stop"):
                if k in body["risk"]:
                    try:
                        r[k] = int(body["risk"][k])
                    except (TypeError, ValueError):
                        pass
            for k in ("profit_target_usdt", "stop_loss_usdt"):
                if k in body["risk"]:
                    try:
                        r[k] = float(body["risk"][k])
                    except (TypeError, ValueError):
                        pass
            changed["risk"] = True

        if "exchanges" in body and isinstance(body["exchanges"], dict):
            for name, vals in body["exchanges"].items():
                if name not in cfg.get("exchanges", {}):
                    continue
                target = cfg["exchanges"][name]
                if "taker_fee" in vals:
                    try:
                        target["taker_fee"] = float(vals["taker_fee"])
                    except (TypeError, ValueError):
                        pass
                if "api_key" in vals and isinstance(vals["api_key"], str):
                    v = vals["api_key"].strip()
                    if v and "…" not in v and v != "***":
                        target["api_key"] = v
                if "api_secret" in vals and isinstance(vals["api_secret"], str):
                    v = vals["api_secret"].strip()
                    if v and v != "***":
                        target["api_secret"] = v
            changed["exchanges"] = True

        if "telegram" in body and isinstance(body["telegram"], dict):
            tg = cfg.setdefault("telegram", {})
            if "enabled" in body["telegram"]:
                tg["enabled"] = bool(body["telegram"]["enabled"])
            if "chat_id" in body["telegram"]:
                tg["chat_id"] = str(body["telegram"]["chat_id"]).strip()
            if "bot_token" in body["telegram"]:
                v = str(body["telegram"]["bot_token"]).strip()
                if v and "…" not in v and v != "***":
                    tg["bot_token"] = v
            changed["telegram"] = True

        if "web" in body and isinstance(body["web"], dict):
            w = cfg.setdefault("web", {})
            if "username" in body["web"]:
                v = str(body["web"]["username"]).strip()
                if v:
                    w["username"] = v
            if "password" in body["web"]:
                v = str(body["web"]["password"])
                if v and v != "***":
                    w["password"] = v
            changed["web"] = True

    return changed
