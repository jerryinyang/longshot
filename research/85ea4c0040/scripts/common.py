"""Shared helpers: paths, polite HTTP client with retry/backoff. Stdlib + requests only."""
import json, os, time, random, threading
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
PROC = os.path.join(ROOT, "data", "processed")
DATA_API = "https://data-api.polymarket.com/v2"
GAMMA_API = "https://gamma-api.polymarket.com"
_local = threading.local()


def session():
    if not hasattr(_local, "s"):
        s = requests.Session()
        s.headers.update({"User-Agent": "research-client/1.0", "Accept": "application/json"})
        _local.s = s
    return _local.s


def get_json(url, params=None, tries=8, timeout=60):
    """GET with retry on 429/5xx honouring Retry-After. Returns parsed JSON or raises."""
    last = None
    for i in range(tries):
        try:
            r = session().get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            last = f"{r.status_code} {r.text[:200]}"
            if r.status_code in (429, 500, 502, 503, 504):
                ra = r.headers.get("Retry-After")
                time.sleep(min(60, float(ra) if ra else 1.5 * (2 ** i)) + random.random())
                continue
            raise RuntimeError(f"HTTP {last} for {url} {params}")
        except (requests.ConnectionError, requests.Timeout) as e:
            last = repr(e)
            time.sleep(1.5 * (2 ** i) + random.random())
    raise RuntimeError(f"gave up: {last} for {url} {params}")


def walk(url, params, max_pages=None):
    """Follow cursor pagination of a Data API v2 list route. Yields (rows, truncated_flag)."""
    p = dict(params)
    pages = 0
    while True:
        j = get_json(url, p)
        rows = j.get("data") or []
        cur = (j.get("pagination") or {}).get("next_cursor")
        pages += 1
        trunc = bool(cur) and max_pages is not None and pages >= max_pages
        yield rows, trunc
        if not cur or trunc:
            return
        p = dict(params)
        p["cursor"] = cur


def jdump(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f)
    os.replace(tmp, path)
