"""Re-verify identifiers of rows carried from 85ea4c0040 (Crossref for DOIs, arXiv API for arXiv ids).
Writes ../raw/carried_recheck.json. Usage: python3 -I recheck_carried.py"""
import csv, json, re, time, os, urllib.request, urllib.parse, difflib
HERE = os.path.dirname(os.path.abspath(__file__))
PRIOR = os.path.join(HERE, "../../../85ea4c0040/stage1_literature/literature_matrix.csv")
CARRY = """snowberg_wolfers_2010_flb ziemba_2023_parimutuel_revisited woodland_2003_mlb_reverse newall_cortis_2021_review
page_clemen_2013_calibration page_2011_yogi_berra angelini_deangelis_singleton_2022 zitzewitz_2026_predictit_limits
zitzewitz_2026_political_bias cardozo_rivero_2026_polymarket_flb burgi_deng_whelan_2025_kalshi becker_2026_wealth_transfer
le_2026_crowd_wisdom qiu_2026_weather_flb clinton_huang_2025_election akey_2026_who_wins fan_2026_whether_when dubach_2026_orderbook
coval_shumway_2001 bondarenko_2014 ilmanen_2012 mitchell_pulvino_2001 abinzano_2015_tennis_exchange
polymarket_docs_maker_rebates polymarket_docs_liquidity_rewards kalshi_fee_schedule polymarket_tick_size_rule
polymarket_docs_resolution polymarket_docs_fees polymarket_docs_negrisk polymarket_holding_rewards
kelly_1956 thorp_2006_kelly maclean_thorp_ziemba_2010 whitrow_2007 grant_johnstone_kwon_2008 busseti_ryu_boyd_2016
baker_mchale_2013 uhrin_sir_hubacek_2021 beygelzimer_langford_pennock_2012 whelan_2024_mutually_exclusive moshrefi_2026_parlays
hanson_2007_lmsr saguillo_2025_arbitrage""".split()
UA = {"User-Agent": "lit-review-script/0.2"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r: return r.read()
rows = {r["id"]: r for r in csv.DictReader(open(PRIOR))}
out = {}
for cid in CARRY:
    r = rows[cid]; ident = r["url_or_doi"]
    doi = re.search(r"10\.\d{4,9}/[^\s;)]+", ident); ax = re.search(r"arxiv\.org/abs/([0-9.]+)", ident)
    res = {"title_prior": r["title"], "identifier": ident}
    try:
        if ax:
            x = get("http://export.arxiv.org/api/query?id_list=" + ax.group(1)).decode()
            t = re.findall(r"<title>(.*?)</title>", x, re.S)[1]
            res.update(via="arxiv_api", title_api=" ".join(t.split()))
        elif doi:
            d = doi.group(0).rstrip(".")
            m = json.loads(get("https://api.crossref.org/works/" + urllib.parse.quote(d)))["message"]
            res.update(via="crossref_api", doi=d, title_api=(m.get("title") or [""])[0])
        else:
            res.update(via="url_only")
    except Exception as ex:
        res.update(via="FAIL", err=str(ex))
    if "title_api" in res:
        res["sim"] = round(difflib.SequenceMatcher(None, res["title_api"].lower(), r["title"].lower()).ratio(), 2)
    out[cid] = res; print(cid, res.get("via"), res.get("sim"), res.get("title_api", "")[:70]); time.sleep(1)
json.dump(out, open(os.path.join(HERE, "../raw/carried_recheck.json"), "w"), indent=1)
