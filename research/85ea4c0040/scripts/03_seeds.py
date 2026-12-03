"""Stage 2 / step 3: supplementary discovery seeds (NOT ground truth).

Pulls the biggest-winners board (one row per winning position) and the PnL leaderboard,
per category and window. Positions whose payout multiple final/initial >= 4 mark wallets
with at least one large long-shot win; used only to widen the candidate pool.
Output: data/processed/seed_winners.parquet, seed_leaderboard.parquet, candidates_seed.txt
"""
import os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA_API, PROC, walk

CATS = ["overall", "politics", "sports", "crypto", "culture", "economics", "tech", "finance",
        "weather", "mentions", "geopolitics", "esports"]
win, lb = [], []
for cat in CATS:
    for per in ("all", "month"):
        try:
            for rows, _ in walk(DATA_API + "/biggest-winners", {"time_period": per, "category": cat, "limit": 1000}, 20):
                for r in rows:
                    r["category"], r["period"] = cat, per
                win += rows
            for rows, _ in walk(DATA_API + "/leaderboard", {"time_period": per, "category": cat, "limit": 1000}, 5):
                for r in rows:
                    r["category"], r["period"] = cat, per
                lb += rows
        except Exception as e:
            print("skip", cat, per, repr(e)[:150])
        print(cat, per, len(win), len(lb), flush=True)
w = pd.DataFrame(win)
w["multiple"] = w.final_value / w.initial_value.clip(lower=1e-9)
w.to_parquet(os.path.join(PROC, "seed_winners.parquet"))
pd.DataFrame(lb).to_parquet(os.path.join(PROC, "seed_leaderboard.parquet"))
seed = w[(w.multiple >= 4) & (w.kind == "market")].user_id.str.lower().drop_duplicates()
seed.to_csv(os.path.join(PROC, "candidates_seed.txt"), index=False, header=False)
print(w.shape, (w.multiple >= 4).sum(), len(seed))
