import math

from src.core.spread import (
    SpreadCalc,
    estimate_net_pnl,
    simulate_buy_by_quote,
    simulate_sell_avg,
)


def test_spread_calc_basic():
    c = SpreadCalc(sell_price=100.0, buy_price=99.0, sell_fee=0.001, buy_fee=0.001)
    # net_sell = 99.9, net_buy = 99.099 → spread ≈ 0.808%
    assert math.isclose(c.spread_pct, (99.9 / 99.099 - 1) * 100, rel_tol=1e-9)


def test_spread_calc_no_edge():
    c = SpreadCalc(sell_price=100.0, buy_price=100.0, sell_fee=0.001, buy_fee=0.001)
    # negatif olmalı (komisyonlar nedeniyle)
    assert c.spread_pct < 0


def test_simulate_sell_avg_partial_walk():
    bids = [(100.0, 5.0), (99.5, 10.0), (99.0, 100.0)]
    avg, filled = simulate_sell_avg(bids, 12.0)
    # 5*100 + 7*99.5 = 500 + 696.5 = 1196.5 / 12 = 99.7083...
    assert math.isclose(filled, 12.0)
    assert math.isclose(avg, 1196.5 / 12.0, rel_tol=1e-9)


def test_simulate_sell_avg_exact_first_level():
    bids = [(100.0, 5.0), (99.5, 10.0)]
    avg, filled = simulate_sell_avg(bids, 5.0)
    assert math.isclose(avg, 100.0)
    assert math.isclose(filled, 5.0)


def test_simulate_sell_avg_empty_book():
    avg, filled = simulate_sell_avg([], 5.0)
    assert avg == 0.0 and filled == 0.0


def test_simulate_buy_by_quote_partial():
    asks = [(100.0, 1.0), (101.0, 2.0)]
    # 100 USDT: tamamı ilk seviyeyi tüketmez (level_cost=100, remaining=100 → tam tüketir)
    avg, filled = simulate_buy_by_quote(asks, 100.0)
    # İlk levelden tam 1 coin, 100 USDT harcandı
    assert math.isclose(filled, 1.0, rel_tol=1e-9)
    assert math.isclose(avg, 100.0)


def test_simulate_buy_by_quote_two_levels():
    asks = [(100.0, 0.5), (101.0, 2.0)]
    # Level1: 50 USDT, 0.5 coin tüketildi; kalan 50 USDT → 50/101 ≈ 0.495 coin
    avg, filled = simulate_buy_by_quote(asks, 100.0)
    expected_filled = 0.5 + 50.0 / 101.0
    expected_avg = 100.0 / expected_filled
    assert math.isclose(filled, expected_filled, rel_tol=1e-9)
    assert math.isclose(avg, expected_avg, rel_tol=1e-9)


def test_estimate_net_pnl_positive():
    # sat 100 USDT (komisyon -0.1) = 99.9 USDT, al 90 USDT (komisyon +0.09) = 90.09 USDT → +9.81
    pnl = estimate_net_pnl(
        sell_avg=1.0, sell_amount=100.0, sell_fee=0.001,
        buy_avg=1.0, buy_quote=90.0, buy_fee=0.001,
    )
    assert math.isclose(pnl, 99.9 - 90.09, rel_tol=1e-9)


if __name__ == "__main__":
    # pytest yoksa elle koşturmak için
    import inspect
    g = globals()
    tests = [(n, f) for n, f in g.items() if n.startswith("test_") and callable(f)]
    ok = fail = 0
    for n, f in tests:
        try:
            f()
            print(f"PASS  {n}")
            ok += 1
        except Exception as e:
            print(f"FAIL  {n}: {e}")
            fail += 1
    print(f"\n{ok} pass, {fail} fail")
    raise SystemExit(0 if fail == 0 else 1)
