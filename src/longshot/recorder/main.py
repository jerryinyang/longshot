"""Step 0 — read-only live Polymarket book / midpoint + external-signal snapshotter.

Run:  python -m longshot.recorder.main --config experiments/00_live_book_recorder/config.json

STRICTLY READ-ONLY: only public GET/POST *query* endpoints are called (Gamma metadata, CLOB /books,
aviationweather, Open-Meteo, Deribit public, Binance public). There is no wallet, key, signer or order
route anywhere in this package.

Streams (zstd JSONL, hourly files under {data_dir}/{stream}/YYYY-MM-DD/HH.jsonl.zst):
  books_{sleeve}  one row per token per snapshot *when the book hash changed* (top-N levels both sides);
                  plus one {"k":"snap"} header row per snapshot listing polled/changed counts, so an
                  absent token row means "unchanged since its previous row" (forward-fill is exact).
                  Every token is re-written in full at the first snapshot of each hourly file.
  meta            market metadata rows (first sight + whenever the universe is rebuilt each hour)
  metar, ensembles, spot, deribit, sharp_odds   external inputs
Track A (plan_v2_pivot rule 10), all isolated from the Cycle 1 tasks above:
  books_favorites favorite-side token of every tracked 80c-99.5c market (same row format; sticky until resolved)
  meta_favorites  metadata row at admission (fav_index, fav_price, token_rec, category, UMA bond/liveness ...)
  resolution      one row per observed Gamma lifecycle change of a tracked market (uma proposed / disputed /
                  resolved, closed, closedTime) -> pre-endDate hold vs post-endDate settlement lag
"""
from __future__ import annotations

import argparse
import json
import logging
import logging.handlers
import os
import signal
import threading
import time

from .. import poly
from ..http import get_json
from . import external, favorites, universe
from .store import DiskGuard, Stream

log = logging.getLogger("recorder")
STOP = threading.Event()


class State:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.root = cfg["data_dir"]
        os.makedirs(self.root, exist_ok=True)
        self.guard = DiskGuard(self.root, cfg.get("min_free_gb", 4.0))
        self.streams: dict[str, Stream] = {}
        self.universe: dict[str, list[dict]] = {}
        self.universe_ts = 0.0
        self.stations: dict[str, dict] = {}
        self.last_hash: dict[tuple[str, str], str] = {}
        self.last_hour: dict[str, str] = {}
        self.status: dict[str, dict] = {}
        self.lock = threading.Lock()
        # Track A: sticky favorite set {market_id: row} and last seen lifecycle state, persisted across restarts
        self.fav_path = os.path.join(self.root, "favorites_sticky.json")
        self.fav_sticky: dict[str, dict] = {}
        self.fav_state: dict[str, str] = {}
        if os.path.exists(self.fav_path):
            try:
                j = json.load(open(self.fav_path))
                self.fav_sticky, self.fav_state = j.get("sticky", {}), j.get("state", {})
            except ValueError:
                log.exception("favorites_sticky.json unreadable; starting empty")

    def save_fav(self):
        with self.lock:
            j = dict(sticky=self.fav_sticky, state=self.fav_state)
            tmp = self.fav_path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(j, f)
            os.replace(tmp, self.fav_path)

    def stream(self, name: str) -> Stream:
        with self.lock:
            if name not in self.streams:
                self.streams[name] = Stream(self.root, name, self.guard)
            return self.streams[name]

    def mark(self, task: str, ok: bool, **info):
        with self.lock:
            s = self.status.setdefault(task, dict(ok=0, err=0))
            s["ok" if ok else "err"] += 1
            s["last_ok" if ok else "last_err"] = int(time.time())
            s.update(info)


def top_levels(levels: list[dict], n: int) -> list[list[float]]:
    """CLOB returns bids ascending / asks descending (best level LAST). Return best-first [[px, size], ...]."""
    out = [[float(x["price"]), float(x["size"])] for x in levels[-n:]]
    out.reverse()
    return out


def book_row(b: dict, t_ms: int, n: int) -> dict:
    bids, asks = b.get("bids") or [], b.get("asks") or []
    r = dict(t=t_ms, a=b.get("asset_id"), bt=int(b.get("timestamp") or 0), h=b.get("hash"),
             b=top_levels(bids, n), s=top_levels(asks, n), nb=len(bids), na=len(asks))
    ltp = b.get("last_trade_price")
    if ltp not in (None, ""):
        r["ltp"] = float(ltp)
    if r["b"] and r["s"]:
        r["mid"] = round((r["b"][0][0] + r["s"][0][0]) / 2, 5)
        r["spr"] = round(r["s"][0][0] - r["b"][0][0], 5)
    return r


def task_universe(st: State):
    sleeves = st.cfg["sleeves"]
    now = time.time()
    uni = {}
    for s in sleeves:
        try:
            uni[s] = universe.BUILDERS[s](now)
        except Exception as e:
            log.exception("universe %s failed", s)
            st.mark(f"universe_{s}", False, msg=str(e)[:200])
            uni[s] = st.universe.get(s, [])  # keep the previous list rather than dropping coverage
            continue
        st.mark(f"universe_{s}", True, n=len(uni[s]))
    with st.lock:
        st.universe, st.universe_ts = uni, now
    t_ms = int(now * 1000)
    # metadata: on first sight of a market, then refreshed every 6h (keeps the stream small)
    seen = st.__dict__.setdefault("_meta_seen", {})
    rows = [dict(t=t_ms, **r) for s in sleeves for r in uni[s] if now - seen.get(r["market_id"], 0) >= 6 * 3600]
    seen.update({r["market_id"]: now for r in rows})
    st.stream("meta").write(rows, now)
    icaos = sorted({r["station"] for r in uni.get("weather", []) if r.get("station")})
    new = [i for i in icaos if i not in st.stations]
    if new:
        try:
            info = external.station_info(new)
            st.stations.update(info)
            st.stream("stations").write([dict(t=t_ms, **v) for v in info.values()], now)
        except Exception:
            log.exception("station_info failed")
    log.info("universe: %s stations=%d", {k: len(v) for k, v in uni.items()}, len(st.stations))


def snapshot_books(st: State, sleeve: str, fast_only: bool = False, rows_u: list[dict] | None = None):
    if rows_u is None:
        rows_u = st.universe.get(sleeve, [])
    if fast_only:
        rows_u = [r for r in rows_u if r.get("fast")]
    toks = [r.get("token_rec") or r.get("token_yes") for r in rows_u]
    toks = [t for t in toks if t]
    if not toks:
        return
    now = time.time()
    t_ms = int(now * 1000)
    stream = st.stream(f"books_{sleeve}")
    hk = stream.hour_key(now)
    full = st.last_hour.get(sleeve) != hk  # first snapshot of a new hourly file: write every token
    try:
        bks = poly.books(toks, batch=st.cfg.get("book_batch", 250))
    except Exception as e:
        st.mark(f"books_{sleeve}", False, msg=str(e)[:200])
        log.warning("books %s failed: %s", sleeve, str(e)[:200])
        return
    n = st.cfg.get("levels", 10)
    out, got = [], set()
    for b in bks:
        a = b.get("asset_id")
        if not a:
            continue
        got.add(a)
        hkey = (sleeve, a)   # per sleeve: a token recorded by two sleeves must be written to both streams
        if not full and st.last_hash.get(hkey) == b.get("hash"):
            continue
        st.last_hash[hkey] = b.get("hash")
        out.append(book_row(b, t_ms, n))
    head = dict(k="snap", t=t_ms, sleeve=sleeve, polled=len(toks), returned=len(got), changed=len(out),
                full=full, fast_only=fast_only, missing=[x for x in toks if x not in got][:50])
    stream.write([head] + out, now)
    if not fast_only:
        st.last_hour[sleeve] = hk
    st.mark(f"books_{sleeve}", True, polled=len(toks), returned=len(got), changed=len(out))


def task_books(st: State):
    for s in st.cfg["sleeves"]:
        snapshot_books(st, s)


def task_books_fast(st: State):
    snapshot_books(st, "weather", fast_only=True)


def task_fav_universe(st: State):
    """Track A: admit new 80c-99.5c favorites (outcome-blind) into the sticky tracked set."""
    fc = st.cfg.get("favorites") or {}
    now = time.time()
    ms = poly.gamma_markets({"closed": "false", "volume_num_min": fc.get("min_vol", 10000), "include_tag": "true"},
                            max_pages=fc.get("max_pages", 400))
    cands = favorites.candidates(ms, fc.get("lo", 0.80), fc.get("hi", 0.995), now=now)
    with st.lock:
        new = favorites.admit(st.fav_sticky, cands, fc.get("cap", 1500), now)
        n_tracked = len(st.fav_sticky)
    t_ms = int(now * 1000)
    st.stream("meta_favorites").write([dict(t=t_ms, **r) for r in new], now)
    st.save_fav()
    st.mark("fav_universe", True, candidates=len(cands), admitted=len(new), tracked=n_tracked)
    log.info("favorites: candidates=%d admitted=%d tracked=%d", len(cands), len(new), n_tracked)


def task_books_favorites(st: State):
    with st.lock:
        rows_u = list(st.fav_sticky.values())
    snapshot_books(st, "favorites", rows_u=rows_u)


def task_resolution(st: State):
    """Track A: log every lifecycle change of tracked favorites; stop tracking once resolved (closed)."""
    with st.lock:
        ids = list(st.fav_sticky)
    if not ids:
        return
    now = time.time()
    t_ms = int(now * 1000)
    rows, seen, n_closed, pending = [], set(), 0, []
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        for closed in ("false", "true"):
            js = get_json(poly.GAMMA + "/markets", [("id", x) for x in chunk] + [("closed", closed), ("limit", 100)],
                          tries=4, timeout=30) or []
            for m in js:
                mid = str(m.get("id"))
                if mid not in st.fav_sticky or mid in seen:
                    continue
                seen.add(mid)
                state = favorites.res_state(m)
                key = favorites.dumps_state(state)
                if st.fav_state.get(mid) == key:
                    continue
                rows.append(favorites.res_row(m, state, st.fav_sticky[mid], t_ms))
                pending.append((mid, key, state["closed"]))
    # commit lifecycle state only if the rows were actually written (the disk guard may drop them): a dropped
    # change is re-emitted on the next poll instead of being lost
    if rows and st.stream("resolution").write(rows, now) == 0:
        st.mark("resolution", False, msg="rows dropped by disk guard; state not advanced")
        return
    with st.lock:
        for mid, key, is_closed in pending:
            if is_closed:
                st.fav_sticky.pop(mid, None)
                st.fav_state.pop(mid, None)
                n_closed += 1
            else:
                st.fav_state[mid] = key
    st.save_fav()
    st.mark("resolution", True, polled=len(ids), returned=len(seen), changes=len(rows), resolved=n_closed)


def task_metar(st: State):
    if st.stations:
        rows = external.metar(sorted(st.stations))
        seen = st.__dict__.setdefault("_metar_seen", set())
        new = [r for r in rows if (r["icao"], r["obs"], r["raw"]) not in seen]
        seen.update((r["icao"], r["obs"], r["raw"]) for r in new)
        if len(seen) > 200_000:
            seen.clear()
        st.stream("metar").write(new)
        st.mark("metar", True, n=len(new))


def task_ensembles(st: State):
    if st.stations:
        rows = external.ensembles(st.stations)
        st.stream("ensembles").write(rows)
        st.mark("ensembles", True, n=len(rows), errs=sum(1 for r in rows if "err" in r))


def task_spot(st: State):
    rows = external.spot()
    st.stream("spot").write(rows)
    st.mark("spot", True, n=len(rows))


def task_deribit(st: State):
    rows = external.deribit_surface()
    st.stream("deribit").write(rows)
    st.mark("deribit", True, n=len(rows), errs=sum(1 for r in rows if "err" in r))


def task_sharp(st: State):
    rows = external.sharp_odds(st.cfg.get("odds_sport_keys"))
    if rows:
        st.stream("sharp_odds").write(rows)
    st.mark("sharp_odds", True, n=len(rows), enabled=bool(os.environ.get("ODDS_API_KEY")))


def task_status(st: State):
    with st.lock:
        d = dict(t=int(time.time()), disk_ok=st.guard.ok(), tasks=dict(st.status),
                 streams={k: dict(rows=v.rows_written, bytes=v.bytes_written, dropped=v.dropped)
                          for k, v in st.streams.items()},
                 universe={**{k: len(v) for k, v in st.universe.items()}, "favorites": len(st.fav_sticky)},
                 stations=len(st.stations))
    tmp = os.path.join(st.root, "status.json.tmp")
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, os.path.join(st.root, "status.json"))


def loop(st: State, name: str, fn, interval: float, offset: float = 0.0):
    """Run fn on wall-clock-aligned ticks (so snapshots across streams share timestamps)."""
    while not STOP.is_set():
        now = time.time()
        nxt = (int((now - offset) // interval) + 1) * interval + offset
        if STOP.wait(max(0.0, nxt - now)):
            return
        t0 = time.time()
        try:
            fn(st)
        except Exception as e:
            st.mark(name, False, msg=str(e)[:200])
            log.exception("task %s failed", name)
        dt = time.time() - t0
        if dt > interval:
            log.warning("task %s overran: %.1fs > %.0fs", name, dt, interval)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--once", action="store_true", help="run every task once and exit (smoke test)")
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    os.makedirs(cfg["data_dir"], exist_ok=True)
    h = logging.handlers.RotatingFileHandler(os.path.join(cfg["data_dir"], "recorder.log"), maxBytes=10_000_000,
                                             backupCount=5)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s",
                        handlers=[h, logging.StreamHandler()])
    st = State(cfg)
    task_universe(st)  # must succeed once before anything else is useful
    iv = cfg["intervals"]
    tasks = [
        ("universe", task_universe, iv["universe"], 30),
        ("books", task_books, iv["books"], 0),
        ("books_fast", task_books_fast, iv["books_fast"], 60),
        ("metar", task_metar, iv["metar"], 15),
        ("ensembles", task_ensembles, iv["ensembles"], 120),
        ("spot", task_spot, iv["spot"], 5),
        ("deribit", task_deribit, iv["deribit"], 20),
        ("sharp_odds", task_sharp, iv["sharp_odds"], 40),
        ("status", task_status, 60, 50),
    ]
    if cfg.get("favorites", {}).get("enabled"):
        fi = cfg["favorites"].get("intervals", {})
        tasks += [
            ("fav_universe", task_fav_universe, fi.get("universe", 900), 45),
            ("books_favorites", task_books_favorites, fi.get("books", 300), 150),
            ("resolution", task_resolution, fi.get("resolution", 600), 210),
        ]
        try:
            task_fav_universe(st)  # isolated: a failure here must never stop the Cycle 1 streams
        except Exception:
            log.exception("initial favorites universe failed")
    if a.once:
        for name, fn, _, _ in tasks[1:]:
            t0 = time.time()
            try:
                fn(st)
                log.info("once %s ok %.1fs", name, time.time() - t0)
            except Exception:
                log.exception("once %s FAILED", name)
        print(json.dumps(json.load(open(os.path.join(st.root, "status.json"))), indent=1))
        return
    signal.signal(signal.SIGTERM, lambda *_: STOP.set())
    signal.signal(signal.SIGINT, lambda *_: STOP.set())
    threads = [threading.Thread(target=loop, args=(st, n, f, i, o), name=n, daemon=True) for n, f, i, o in tasks]
    for t in threads:
        t.start()
    log.info("recorder started: %s", {n: i for n, _, i, _ in tasks})
    while not STOP.is_set():
        STOP.wait(5)
    log.info("recorder stopping")


if __name__ == "__main__":
    main()
