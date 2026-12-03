"""Readers for recorder streams: rebuild exact per-snapshot book state (forward-filling unchanged books)."""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

from .store import read_stream

ROOT = os.environ.get("LONGSHOT_REC_DATA", "/srv/longshot-data/recorder")


def files(stream: str, root: str = ROOT, start: str | None = None, end: str | None = None) -> list[str]:
    """Hourly files of a stream, optionally limited to UTC dates [start, end] ('YYYY-MM-DD')."""
    out = []
    for d in sorted(glob.glob(os.path.join(root, stream, "*"))):
        day = os.path.basename(d)
        if (start and day < start) or (end and day > end):
            continue
        out += sorted(glob.glob(os.path.join(d, "*.jsonl.zst")))
    return out


def rows(stream: str, **kw):
    for f in files(stream, **kw):
        yield from read_stream(f)


def meta(root: str = ROOT, **kw) -> pd.DataFrame:
    """Latest metadata row per market (token_yes is the recorded book)."""
    d = pd.DataFrame(list(rows("meta", root=root, **kw)))
    if d.empty:
        return d
    return d.sort_values("t").drop_duplicates("market_id", keep="last").reset_index(drop=True)


def depth_within(levels: list, ref: float, width: float) -> float:
    """USD resting within `width` of `ref` on one side (levels are best-first [[px, size], ...])."""
    return float(sum(p * s for p, s in levels if abs(p - ref) <= width + 1e-9))


def book_features(r: dict) -> dict:
    b, s = r.get("b") or [], r.get("s") or []
    bb, ba = (b[0][0] if b else np.nan), (s[0][0] if s else np.nan)
    mid = (bb + ba) / 2 if b and s else np.nan
    return dict(t=r["t"], token=r["a"], bid=bb, ask=ba, mid=mid, spread=ba - bb if b and s else np.nan,
                bid_sz=b[0][1] if b else 0.0, ask_sz=s[0][1] if s else 0.0,
                bid_usd_2c=depth_within(b, mid, 0.02) if b and s else 0.0,
                ask_usd_2c=depth_within(s, mid, 0.02) if b and s else 0.0,
                bid_usd_top10=float(sum(p * q for p, q in b)), ask_usd_top10=float(sum(p * q for p, q in s)),
                ltp=r.get("ltp", np.nan))


def snapshots(sleeve: str, root: str = ROOT, **kw) -> pd.DataFrame:
    """Per-token book features at every REGULAR (5-min) snapshot; unchanged books are forward-filled.

    Header rows {"k":"snap"} delimit snapshots: a live token without its own row in a snapshot is unchanged
    since its previous row (`t_book` keeps the time the book was last written). The first snapshot of each
    hourly file is `full` and redefines the live token set, so a delisted token is forward-filled for at
    most one hour. Tokens the CLOB returned no book for (`missing`) are skipped for that snapshot. Fast
    (2-min weather) snapshots update state but emit no rows here — use `changes()` for the raw event stream.
    """
    out, last, live = [], {}, set()
    cur = None  # (t, missing, emit)

    def flush():
        if cur is None or not cur[2]:
            return
        t, missing, _ = cur
        for tok in live:
            if tok in missing:
                continue
            f = dict(last[tok])
            f["t_book"], f["t"] = f["t"], t
            out.append(f)

    for r in rows(f"books_{sleeve}", root=root, **kw):
        if r.get("k") == "snap":
            flush()
            cur = (r["t"], set(r.get("missing") or []), not r.get("fast_only"))
            if r.get("full"):
                live = set()
            continue
        last[r["a"]] = book_features(r)
        live.add(r["a"])
    flush()
    return pd.DataFrame(out)


def changes(sleeve: str, root: str = ROOT, **kw) -> pd.DataFrame:
    """Raw changed-book rows (regular + fast snapshots) as features; no forward fill."""
    return pd.DataFrame([book_features(r) for r in rows(f"books_{sleeve}", root=root, **kw) if r.get("k") != "snap"])
