"""Track A recorder extension: outcome-blind favorite admission, sticky tracking, UMA resolution state rows."""
import json

from longshot.recorder import favorites as F


def _m(i, px, liq=1000.0, tags=("sports",), **kw):
    d = dict(id=str(i), conditionId=f"0x{i}", question=f"q{i}", outcomes='["Yes","No"]', outcomePrices=json.dumps([str(x) for x in px]),
             clobTokenIds=json.dumps([f"y{i}", f"n{i}"]), volumeNum=50000, liquidityNum=liq, closed=False, active=True,
             enableOrderBook=True, acceptingOrders=True, endDate="2026-12-10T00:00:00Z",
             tags=[dict(slug=t) for t in tags], events=[dict(id="e1", slug="e", title="E")])
    d.update(kw)
    return d


def test_candidate_picks_favorite_side_token_in_band():
    c = F.candidates([_m(1, (0.07, 0.93)), _m(2, (0.5, 0.5)), _m(3, (0.999, 0.001)), _m(4, (0.85, 0.15)),
                      _m(5, (0.9, 0.1), acceptingOrders=False)])
    got = {r["market_id"]: r for r in c}
    assert set(got) == {"1", "4"}
    assert got["1"]["token_rec"] == "n1" and got["1"]["fav_index"] == 1 and abs(got["1"]["fav_price"] - 0.93) < 1e-9
    assert got["4"]["token_rec"] == "y4" and got["4"]["fav_index"] == 0
    assert got["1"]["cat"] == "sports"


def test_candidates_round_robin_across_categories():
    ms = [_m(i, (0.9, 0.1), liq=1000 - i, tags=("sports",)) for i in range(5)] + [_m(10, (0.9, 0.1), liq=1.0, tags=("weather",))]
    order = [r["market_id"] for r in F.candidates(ms)]
    assert order[:2] == ["0", "10"]        # most liquid of each category first, even if weather is far less liquid


def test_admission_is_sticky_and_capped():
    sticky = {}
    c1 = [dict(market_id=str(i), token_rec=f"t{i}", fav_price=0.9) for i in range(5)]
    new = F.admit(sticky, c1, cap=3, now=100.0)
    assert [r["market_id"] for r in new] == ["0", "1", "2"] and len(sticky) == 3
    assert all(r["admit_t"] == 100.0 for r in sticky.values())
    # market 0 collapses out of the band (not in the candidate list anymore): it must stay tracked
    c2 = [dict(market_id=str(i), token_rec=f"t{i}", fav_price=0.9) for i in (1, 2, 3, 4)]
    new = F.admit(sticky, c2, cap=3, now=200.0)
    assert new == [] and set(sticky) == {"0", "1", "2"} and sticky["0"]["admit_t"] == 100.0
    # a slot frees only when a tracked market is resolved and removed
    del sticky["0"]
    new = F.admit(sticky, c2, cap=3, now=300.0)
    assert [r["market_id"] for r in new] == ["3"] and sticky["3"]["admit_t"] == 300.0


def test_resolution_state_changes_only_on_lifecycle_fields():
    a = _m(1, (0.07, 0.93), umaResolutionStatuses="[]")
    b = _m(1, (0.01, 0.99), umaResolutionStatuses="[]")                      # price drift on an open market: no event
    assert F.res_state(a) == F.res_state(b)
    c = _m(1, (0.01, 0.99), umaResolutionStatuses='["proposed"]')
    assert F.res_state(c) != F.res_state(a)
    d = _m(1, (0, 1), umaResolutionStatuses='["proposed","resolved"]', closed=True, closedTime="2026-12-10 02:00:00+00")
    s = F.res_state(d)
    assert s != F.res_state(c) and s["closed"] and s["winner_index"] == 1
    row = F.res_row(d, s, dict(fav_index=1, fav_price=0.93, admit_t=5.0), t_ms=1000)
    assert row["fav_won"] is True and row["market_id"] == "1" and row["end_date"] == "2026-12-10T00:00:00Z"


def test_near_term_scheduled_end_first_within_category():
    from longshot.recorder.universe import _ts
    now = _ts("2026-12-03T00:00:00Z")
    ms = [_m(1, (0.9, 0.1), liq=9e6, endDate="2028-11-08T00:00:00Z"), _m(2, (0.9, 0.1), liq=10.0, endDate="2026-12-05T00:00:00Z")]
    assert [r["market_id"] for r in F.candidates(ms, now=now)] == ["2", "1"]


def test_book_hash_state_is_per_sleeve(tmp_path, monkeypatch):
    """A token recorded by two sleeves (a Cycle 1 sleeve and favorites) must be written to BOTH streams when its
    book changes: the change-detection hash must not be shared across sleeves."""
    import glob
    from longshot.recorder import main as M
    from longshot.recorder.store import read_stream

    st = M.State(dict(data_dir=str(tmp_path), min_free_gb=0.0, sleeves=["sports"], levels=5))
    st.universe = {"sports": [dict(token_yes="tok")]}
    fav_rows = [dict(token_rec="tok")]
    book = dict(asset_id="tok", hash="h0", bids=[dict(price="0.90", size="5")], asks=[dict(price="0.92", size="5")], timestamp="1")
    monkeypatch.setattr(M.poly, "books", lambda toks, batch=250: [dict(book)])
    M.snapshot_books(st, "sports")
    M.snapshot_books(st, "favorites", rows_u=fav_rows)
    book["hash"] = "h1"
    M.snapshot_books(st, "favorites", rows_u=fav_rows)      # favorites sees the change first
    M.snapshot_books(st, "sports")                          # sports must still record it

    def hashes(stream):
        return [r["h"] for f in sorted(glob.glob(str(tmp_path / stream / "*" / "*"))) for r in read_stream(f) if r.get("k") != "snap"]
    assert hashes("books_sports") == ["h0", "h1"]
    assert hashes("books_favorites") == ["h0", "h1"]


def test_resolution_state_not_advanced_when_write_is_dropped(tmp_path, monkeypatch):
    """If the disk guard drops the resolution rows, the market must stay tracked and the change must be re-emitted
    on the next poll (otherwise a resolution would be lost forever)."""
    import glob
    from longshot.recorder import main as M
    from longshot.recorder.store import read_stream

    st = M.State(dict(data_dir=str(tmp_path), min_free_gb=0.0, sleeves=[], levels=5))
    st.fav_sticky = {"1": dict(market_id="1", token_rec="n1", fav_index=1, fav_price=0.93, admit_t=1.0)}
    closed = _m(1, (0, 1), umaResolutionStatuses='["proposed","resolved"]', closed=True, closedTime="2026-12-10 02:00:00+00")
    monkeypatch.setattr(M, "get_json", lambda url, params, **kw: [closed] if ("closed", "true") in params else [])
    monkeypatch.setattr(st.guard, "ok", lambda: False)          # disk full: writes are dropped
    M.task_resolution(st)
    assert "1" in st.fav_sticky
    monkeypatch.setattr(st.guard, "ok", lambda: True)
    M.task_resolution(st)
    rows = [r for f in glob.glob(str(tmp_path / "resolution" / "*" / "*")) for r in read_stream(f)]
    assert len(rows) == 1 and rows[0]["closed"] and rows[0]["fav_won"] is True and "1" not in st.fav_sticky
