#!/usr/bin/env python3
"""Schema probe for Polymarket Data API v2, Gamma, CLOB, and Goldsky subgraphs."""
import json
import os
import ssl
import urllib.request

HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def make_ssl_context():
    cafile = "/etc/ssl/cert.pem" if os.path.exists("/etc/ssl/cert.pem") else None
    ctx = ssl.create_default_context(cafile=cafile)
    env_ca = os.environ.get("SSL_CERT_FILE")
    if env_ca and os.path.exists(env_ca) and env_ca != cafile:
        ctx.load_verify_locations(cafile=env_ca)
    return ctx


SSL_CTX = make_ssl_context()


def fetch(url, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = dict(HEADERS)
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=15, context=SSL_CTX) as r:
        return json.loads(r.read().decode("utf-8"))

def safe_fetch(label, url, body=None):
    try:
        res = fetch(url, body)
        l = len(res) if hasattr(res, "__len__") else "N/A"
        print(f"[OK] {label}: type={type(res).__name__}, len={l}")
        return res
    except Exception as e:
        print(f"[ERR] {label} ({url}): {e}")
        return None

def main():
    addr = None
    lb = safe_fetch("v2 leaderboard", "https://data-api.polymarket.com/v2/leaderboard?category=OVERALL&timePeriod=ALL&orderBy=PNL&limit=5")
    if lb:
        items = lb if isinstance(lb, list) else lb.get("data") or lb.get("results") or []
        print("  lb keys/sample:", json.dumps(items[0] if items else lb)[:350])
        if items:
            addr = items[0].get("proxyWallet") or items[0].get("user") or items[0].get("address")

    tr = safe_fetch("v2 trades", "https://data-api.polymarket.com/v2/trades?limit=5")
    if tr:
        items = tr if isinstance(tr, list) else tr.get("data") or []
        print("  tr sample:", json.dumps(items[0] if items else tr)[:350])
        if not addr and items:
            addr = items[0].get("proxyWallet") or items[0].get("user")

    if addr:
        act = safe_fetch(f"v2 activity ({addr[:10]})", f"https://data-api.polymarket.com/v2/activity?user={addr}&limit=10")
        if act:
            items = act if isinstance(act, list) else act.get("data") or []
            print("  act sample:", json.dumps(items[0] if items else act)[:350])
            print("  act types:", set(a.get("type") for a in items if isinstance(a, dict)))

        cp = safe_fetch(f"v2 closed-positions ({addr[:10]})", f"https://data-api.polymarket.com/v2/closed-positions?user={addr}&limit=10")
        if cp:
            items = cp if isinstance(cp, list) else cp.get("data") or []
            print("  cp sample:", json.dumps(items[0] if items else cp)[:350])

        pos = safe_fetch(f"v2 positions ({addr[:10]})", f"https://data-api.polymarket.com/v2/positions?user={addr}&limit=5")
        if pos:
            items = pos if isinstance(pos, list) else pos.get("data") or []
            print("  pos sample:", json.dumps(items[0] if items else pos)[:300])

    # Probe Goldsky orderbook subgraph
    gs_url = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/orderbook-subgraph/0.0.1/gn"
    gs = safe_fetch("Goldsky orderbook", gs_url, {"query": "{ orderFilledEvents(first: 2, orderBy: timestamp, orderDirection: desc) { id timestamp maker taker makerAssetId takerAssetId makerAmountFilled takerAmountFilled } }"})
    if gs:
        print("  gs sample:", json.dumps(gs)[:350])

    gs_act_url = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/activity-subgraph/0.0.4/gn"
    gs_act = safe_fetch("Goldsky activity", gs_act_url, {"query": "{ splits(first: 2, orderBy: timestamp, orderDirection: desc) { id timestamp stakeholder condition amount } }"})
    if gs_act:
        print("  gs_act sample:", json.dumps(gs_act)[:350])

if __name__ == "__main__":
    main()
