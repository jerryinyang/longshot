"""Verification helpers: Crossref DOI lookup, Crossref/OpenAlex search, arXiv id lookup.
Raw responses saved to ../raw/. Generic User-Agent; no personal details.
Usage:
  python3 -I lit.py doi <doi> [<doi> ...]
  python3 -I lit.py cr "<query>" [...]          (crossref bibliographic search, top 4)
  python3 -I lit.py oa "<query>" [...]          (openalex search, top 6)
  python3 -I lit.py arxiv <id> [...]
  python3 -I lit.py arxq "<query>"              (arXiv search, top 10)
"""
import json, sys, re, os, time, hashlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
UA = {"User-Agent": "lit-review-script/0.2"}
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "raw")
os.makedirs(RAW, exist_ok=True)

def get(url, tries=5):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as ex:
            err = ex; time.sleep(4 * (a + 1))
    raise err

def save(kind, key, data):
    fn = os.path.join(RAW, f"{kind}_{re.sub('[^A-Za-z0-9._-]+','_',key)[:80]}.json")
    open(fn, "wb").write(data if isinstance(data, bytes) else data.encode())

def inv(ix):
    if not ix: return ""
    pos = {i: w for w, idxs in ix.items() for i in idxs}
    return " ".join(pos[i] for i in sorted(pos))

def cr_fmt(it):
    t = (it.get("title") or [""])[0]
    yr = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
    au = "; ".join(f"{a.get('given','')} {a.get('family','')}".strip() for a in it.get("author", [])[:6])
    v = (it.get("container-title") or [""])[0]
    ab = re.sub("<[^>]+>", "", it.get("abstract", "") or "")
    return f"{yr} | {t} | {au} | {v} | doi:{it.get('DOI')} | type={it.get('type')}\n   ABS: {ab[:1800]}"

def doi(d):
    raw = get("https://api.crossref.org/works/" + urllib.parse.quote(d))
    save("crossref_doi", d, raw)
    print(cr_fmt(json.loads(raw)["message"]))
    # Semantic Scholar abstract fallback (OpenAlex daily budget exhausted on this IP)
    try:
        o = get("https://api.semanticscholar.org/graph/v1/paper/DOI:" + urllib.parse.quote(d) + "?fields=title,abstract,year,venue,externalIds,citationCount,openAccessPdf", tries=1)
        save("s2_doi", d, o); w = json.loads(o)
        print(f"   S2: {w.get('paperId')} cited={w.get('citationCount')} pdf={(w.get('openAccessPdf') or {}).get('url')}\n   S2-ABS: {(w.get('abstract') or '')[:1800]}")
    except Exception as ex:
        print("   S2: none", ex)

def cr(q):
    raw = get("https://api.crossref.org/works?rows=4&query.bibliographic=" + urllib.parse.quote(q))
    save("crossref_q", q, raw)
    print("==", q)
    for it in json.loads(raw)["message"]["items"]:
        print("  ", cr_fmt(it).split("\n")[0])

def oa(q):
    raw = get("https://api.openalex.org/works?per-page=6&search=" + urllib.parse.quote(q))
    save("openalex_q", q, raw)
    print("==", q)
    for w in json.loads(raw)["results"]:
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
        au = "; ".join(a["author"]["display_name"] for a in w.get("authorships", [])[:5])
        print(f"   {w.get('publication_year')} | {w.get('title')} | {au} | {src} | {w.get('doi')} | {w.get('id')} | cit={w.get('cited_by_count')} | abs={len(inv(w.get('abstract_inverted_index')))}")

NS = {"a": "http://www.w3.org/2005/Atom"}
def ax_print(root):
    for e in root.findall("a:entry", NS):
        t = " ".join(e.find("a:title", NS).text.split())
        au = "; ".join(a.find("a:name", NS).text for a in e.findall("a:author", NS)[:6])
        print(f"   {e.find('a:published', NS).text[:10]} | {t} | {au} | {e.find('a:id', NS).text}\n   ABS: {' '.join(e.find('a:summary', NS).text.split())[:1800]}")

def arxiv(i):
    raw = get("http://export.arxiv.org/api/query?id_list=" + i)
    save("arxiv_id", i, raw); ax_print(ET.fromstring(raw))

def arxq(q):
    raw = get("http://export.arxiv.org/api/query?max_results=10&search_query=" + urllib.parse.quote(q))
    save("arxiv_q", q, raw); print("==", q); ax_print(ET.fromstring(raw))

def s2q(q):
    raw = get("https://api.semanticscholar.org/graph/v1/paper/search?limit=8&fields=title,year,authors,venue,externalIds,citationCount,abstract&query=" + urllib.parse.quote(q))
    save("s2_q", q, raw); print("==", q)
    for p in json.loads(raw).get("data", []):
        au = "; ".join(a["name"] for a in p.get("authors", [])[:5])
        print(f"   {p.get('year')} | {p.get('title')} | {au} | {p.get('venue')} | {p.get('externalIds')} | cit={p.get('citationCount')} | abs={len(p.get('abstract') or '')}")

if __name__ == "__main__":
    fn = {"s2q": s2q, "doi": doi, "cr": cr, "oa": oa, "arxiv": arxiv, "arxq": arxq}[sys.argv[1]]
    for a in sys.argv[2:]:
        try: fn(a)
        except Exception as ex: print("FAIL", a, ex)
        time.sleep(3)
