"""Build the compact Track A tape from the Cycle 1 sampled trade table (research run 85ea4c0040, 2,808 markets,
12.46M wallet-side fills, both feeds pulled in full, no truncated market).

Run (server): python -m longshot.track_a.prep /dev/shm/ta_in/trades.parquet
Writes {DATA}/tape.parquet (all fills, slim dtypes) and {DATA}/markets.parquet (one row per market).
"""
import sys

import numpy as np
import pandas as pd

from .common import DATA, sched_ts

MCOLS = ["condition_id", "category", "tier", "weight", "volume", "neg_risk", "winner_index", "closed_time_ts",
         "end_date_ts", "start_date_ts", "created_at_ts", "game_start_ts", "event_finished_ts", "event_id",
         "fee_type", "question", "sports_type", "fee_rate"]


def main(src: str):
    t = pd.read_parquet(src, columns=MCOLS + ["proxy_wallet", "side", "size", "price", "timestamp", "outcome_index",
                                              "is_taker", "label"])
    m = t.drop_duplicates("condition_id")[MCOLS].reset_index(drop=True)
    m["event"] = m.event_id.fillna(m.condition_id)          # canonical event (NegRisk legs share one event)
    m["sched_ts"] = sched_ts(m.category, m.game_start_ts, m.end_date_ts)
    m["mkt"] = np.arange(len(m), dtype="int32")
    m.to_parquet(f"{DATA}/markets.parquet")
    code = m.set_index("condition_id").mkt
    out = pd.DataFrame(dict(
        mkt=t.condition_id.map(code).astype("int32"), ts=t.timestamp.astype("int64"),
        price=t.price.astype("float32"), size=t["size"].astype("float32"), oi=t.outcome_index.astype("int8"),
        buy=(t.side == "BUY"), taker=t.is_taker.astype(bool), wallet=t.proxy_wallet.astype("category")))
    out = out.sort_values(["mkt", "ts"], kind="stable").reset_index(drop=True)
    out.to_parquet(f"{DATA}/tape.parquet", compression="zstd")
    print(len(out), len(m), out.wallet.nunique())


if __name__ == "__main__":
    main(sys.argv[1])
