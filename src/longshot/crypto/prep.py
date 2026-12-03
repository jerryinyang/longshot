"""E2 step 1b: finalise the in-scope universe from universe_raw.parquet (re-parse, exclusions log).

python -m longshot.crypto.prep --out /srv/longshot-data/e2
Writes universe.parquet (in-scope, cleanly resolved, life >= 1.25d) and exclusions.csv.
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

from .parse import parse_market, touch_window_start


def ts(s: pd.Series) -> pd.Series:
    d = pd.to_datetime(s, format="ISO8601", utc=True, errors="coerce")
    return (d - pd.Timestamp("1970-01-01", tz="UTC")) / pd.Timedelta(seconds=1)


def fee_params(fs: str) -> tuple[float, float]:
    try:
        d = json.loads(fs) if fs else {}
    except ValueError:
        d = {}
    if not isinstance(d, dict):
        return 0.0, 1.0
    return float(d.get("rate") or 0.0), float(d.get("exponent") or 1.0)


def finalize(out: str) -> pd.DataFrame:
    u = pd.read_parquet(os.path.join(out, "universe_raw.parquet"))
    for c in ("question", "desc_head", "series_slug", "tags", "slug", "group_item_title"):
        u[c] = u[c].fillna("").astype(str)
    P = [parse_market(r.question, r.desc_head, r.series_slug or "", r.tags, r.slug or "", r.neg_risk,
                      r.group_item_title or "") for r in u.itertuples()]
    for k in P[0]:
        u["p_" + k] = [p[k] for p in P]
    u["end_ts"] = ts(u.end_date)
    u["start_ts"] = ts(u.start_date)
    u["created_ts"] = ts(u.created_at)
    u["start_ts"] = np.where(u.start_date.isna(), u.created_ts, u.start_ts)
    op = u.outcome_prices.map(json.loads)
    u["y_yes"] = [1.0 if o[:1] == ["1"] and o[1:2] == ["0"] else (0.0 if o[:1] == ["0"] and o[1:2] == ["1"] else np.nan) for o in op]
    u["life_d"] = (u.end_ts - u.start_ts) / 86400
    fp = u.fee_schedule.map(fee_params)
    u["fee_rate"] = np.where(u.fees_enabled, [f[0] for f in fp], 0.0)
    u["fee_exp"] = [f[1] for f in fp]
    reason = u.p_reason.where(~u.p_ok, "")
    reason = np.where((reason == "") & u.y_yes.isna(), "not_cleanly_resolved", reason)
    reason = np.where((reason == "") & ~(u.life_d >= 1.25), "life_lt_1.25d", reason)
    reason = np.where((reason == "") & (u.token_yes.isna() | u.condition_id.isna()), "no_tokens", reason)
    u["reason"] = reason
    ex = (u.assign(reason=u.reason.replace("", "IN_SCOPE")).groupby(["reason"])
          .agg(markets=("market_id", "size"), volume=("volume", "sum")).reset_index().sort_values("markets", ascending=False))
    s = u[u.reason == ""].copy()
    ws = [touch_window_start(q, e, st) if p == "TOUCH" else (st, "n/a")
          for q, e, st, p in zip(s.question, s.end_ts, s.start_ts, s.p_payoff)]
    s["win_start_ts"] = [w[0] for w in ws]
    s["win_kind"] = [w[1] for w in ws]
    s = s.rename(columns={"p_payoff": "payoff", "p_asset": "asset", "p_pair": "pair", "p_strike": "strike",
                          "p_direction": "direction"})
    keep = ["market_id", "condition_id", "question", "slug", "token_yes", "token_no", "volume", "start_ts", "end_ts",
            "closed_time", "fee_rate", "fee_exp", "fees_enabled", "tick", "event_id", "event_slug", "series_slug",
            "payoff", "asset", "pair", "strike", "direction", "y_yes", "life_d", "win_start_ts", "win_kind"]
    s = s[keep].reset_index(drop=True)
    s.to_parquet(os.path.join(out, "universe.parquet"))
    return s, ex


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e2")
    ap.add_argument("--results", default="/srv/longshot/experiments/E2_crypto_barrier_replay/results")
    a = ap.parse_args()
    s, ex = finalize(a.out)
    os.makedirs(a.results, exist_ok=True)
    ex.to_csv(os.path.join(a.results, "universe_exclusions.csv"), index=False)
    print(ex.to_string())
    print(s.groupby(["payoff", "asset"]).agg(n=("volume", "size"), v10k=("volume", lambda x: (x >= 10000).sum())).to_string())
    print(s.groupby(["fee_rate", "fee_exp"]).size())
    print(s.win_kind.value_counts())
