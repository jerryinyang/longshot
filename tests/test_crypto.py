import numpy as np

from longshot.crypto import models
from longshot.crypto.parse import parse_market, touch_window_start

TOUCH_D = ('This market will immediately resolve to "Yes" if any Binance 1-minute candle for BTC/USDT during the date '
           'range specified in the title has a final "High" price equal to or greater than the price.')
TERM_D = ('This market will resolve to "Yes" if the Binance 1 minute candle for ETH/USDT 12:00 in the ET timezone (noon) '
          'on the date specified in the title has a final "Close" price higher than the price specified.')


def test_parse_touch_up_down():
    r = parse_market("Will Bitcoin reach $80,000 February 23-March 1?", TOUCH_D, "bitcoin-hit-price-weekly", group_item_title="↑ 80,000")
    assert r["ok"] and r["payoff"] == "TOUCH" and r["direction"] == 1 and r["strike"] == 80000 and r["pair"] == "BTCUSDT"
    r = parse_market("Will Bitcoin dip to $60,000 by December 31, 2026?", TOUCH_D.replace("High", "Low"), "bitcoin-hit-price-monthly")
    assert r["ok"] and r["direction"] == -1 and r["strike"] == 60000
    assert parse_market("Will Bitcoin reach $100,000 March 30-April 5?", TOUCH_D)["strike"] == 100000
    assert parse_market("Will Bitcoin reach $1M by June 30?", TOUCH_D)["strike"] == 1e6
    assert parse_market("Will XRP dip to $1.10 in March?", TOUCH_D.replace("BTC", "XRP").replace("High", "Low"))["strike"] == 1.10


def test_parse_terminal_and_units():
    r = parse_market("Will the price of Ethereum be above $2,200 on October 16?", TERM_D, "ethereum-multi-strikes-weekly")
    assert r["ok"] and r["payoff"] == "TERMINAL" and r["direction"] == 1 and r["strike"] == 2200 and r["asset"] == "ETH"
    r = parse_market("Will the price of Bitcoin be less than $100K on June 27?", TERM_D.replace("ETH", "BTC"), "x")
    assert r["ok"] and r["direction"] == -1 and r["strike"] == 100000


def test_parse_exclusions():
    assert parse_market("Bitcoin Up or Down - June 9, 4 PM ET", TERM_D)["reason"] == "crypto_updown"
    assert parse_market("Will the price of Solana be between $120 and $130 on December 15?", TERM_D, neg_risk=True)["reason"] == "negrisk_bracket"
    assert parse_market("Bitcoin above 65,600 on November 16, 9AM ET?", TERM_D, "bitcoin-multi-strikes-hourly")["reason"] == "intraday_recurrence"
    assert parse_market("Will Bitcoin dip to $69,000 on May 28?", TOUCH_D, "bitcoin-hit-price-daily")["reason"] == "intraday_recurrence"
    assert parse_market("Will Hyperliquid reach $88 in September?", "resolves per Hyperliquid HYPE/USDC")["reason"] == "non_binance_source"


def test_touch_window_start():
    end = 1772427600.0  # 2026-03-02T05:00:00Z == 00:00 ET Mar 2
    ws, kind = touch_window_start("Will Bitcoin reach $80,000 February 23-March 1?", end, 0)
    assert kind == "range" and ws == 1771822800.0  # 2026-02-23T05:00:00Z
    ws, kind = touch_window_start("Will Ethereum reach $2,100 in February?", end - 86400, 0)
    assert kind == "month" and ws == 1769922000.0  # 2026-02-01T05:00:00Z


def test_barrier_closed_forms():
    s = 0.5 * np.sqrt(7 / 365)
    b = np.log(1.10)
    pt, pT = models.touch_up(b, s), models.terminal_above(b, s)
    assert 0 < pT < pt < 1 and 1.8 < pt / pT < 2.3          # reflection: touch ~ 2x terminal
    assert models.touch_up(-0.01, s) == 1.0 and models.touch_down(0.01, s) == 1.0
    assert abs(models.terminal_above(b, s) + models.terminal_below(b, s) - 1) < 1e-12
    # Monte Carlo check of the down-touch formula
    rng = np.random.default_rng(0)
    n, steps = 20000, 2000
    x = np.cumsum(rng.normal(-0.5 * s * s / steps, s / np.sqrt(steps), (n, steps)), axis=1)
    mc = (x.min(axis=1) <= np.log(0.92)).mean()
    assert abs(mc - models.touch_down(np.log(0.92), s)) < 0.015


def test_ttable_limits_and_fat_tails():
    tt = models.TTable(nu=4.0, paths=40000)
    pay = np.array(["TERMINAL", "TOUCH", "TOUCH", "TERMINAL"])
    d = np.array([1, 1, 1, -1])
    p = tt.prob_yes(pay, d, np.array([0.0, -0.1, 0.25, 0.0]), 0.004, 168.0)
    assert abs(p[0] - 0.5) < 0.02 and p[1] == 1.0 and 0 <= p[2] < 0.01 and abs(p[3] - 0.5) < 0.02
    # far-tail 1-step exceedance is fatter than Gaussian
    far = tt.prob_yes(np.array(["TERMINAL"]), np.array([1]), np.array([0.004 * 4]), 0.004, 1.0)[0]
    assert far > 3.2e-5 * 5


def test_har_no_lookahead():
    rng = np.random.default_rng(1)
    rv = np.exp(rng.normal(-7, 0.5, 300))
    f1 = models.har_forecast(rv)[7]
    rv2 = rv.copy(); rv2[200:] *= 50
    f2 = models.har_forecast(rv2)[7]
    assert np.allclose(f1[:200], f2[:200], equal_nan=True)   # forecasts through day 199 ignore later data
