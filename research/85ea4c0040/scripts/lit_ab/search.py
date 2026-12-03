"""Query OpenAlex / arXiv / Semantic Scholar and dump compact records.
Usage: python3 -I search.py <source> <outfile> <query...>
source in {oa, arxiv, s2}
"""
import json, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET

UA = {"User-Agent": "lit-review-script/0.1"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def inv_abstract(inv):
    if not inv:
        return ""
    pos = {}
    for w, idxs in inv.items():
        for i in idxs:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def oa(q, n=25):
    url = "https://api.openalex.org/works?search=" + urllib.parse.quote(q) + f"&per-page={n}&sort=relevance_score:desc"
    d = json.loads(get(url))
    out = []
    for w in d.get("results", []):
        loc = w.get("primary_location") or {}
        src = (loc.get("source") or {}).get("display_name")
        oa_url = (w.get("open_access") or {}).get("oa_url")
        out.append({
            "title": w.get("title"), "year": w.get("publication_year"),
            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])][:6],
            "venue": src, "doi": w.get("doi"), "id": w.get("id"), "oa_url": oa_url,
            "cited": w.get("cited_by_count"), "type": w.get("type"),
            "abstract": inv_abstract(w.get("abstract_inverted_index"))[:1500],
        })
    return out


def arxiv(q, n=25):
    url = "http://export.arxiv.org/api/query?search_query=" + urllib.parse.quote(q) + f"&max_results={n}&sortBy=relevance"
    root = ET.fromstring(get(url))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in root.findall("a:entry", ns):
        out.append({
            "title": " ".join(e.find("a:title", ns).text.split()),
            "year": e.find("a:published", ns).text[:4],
            "authors": [a.find("a:name", ns).text for a in e.findall("a:author", ns)][:6],
            "id": e.find("a:id", ns).text,
            "abstract": " ".join(e.find("a:summary", ns).text.split())[:1500],
        })
    return out


def s2(q, n=25):
    url = ("https://api.semanticscholar.org/graph/v1/paper/search?query=" + urllib.parse.quote(q)
           + f"&limit={n}&fields=title,year,authors,venue,externalIds,abstract,citationCount,openAccessPdf,url")
    for attempt in range(4):
        try:
            d = json.loads(get(url))
            break
        except Exception as ex:  # rate limit
            time.sleep(5 * (attempt + 1))
    else:
        return []
    out = []
    for p in d.get("data", []):
        out.append({
            "title": p.get("title"), "year": p.get("year"),
            "authors": [a["name"] for a in p.get("authors", [])][:6], "venue": p.get("venue"),
            "ids": p.get("externalIds"), "url": p.get("url"), "cited": p.get("citationCount"),
            "pdf": (p.get("openAccessPdf") or {}).get("url"),
            "abstract": (p.get("abstract") or "")[:1500],
        })
    return out


if __name__ == "__main__":
    src, outf, q = sys.argv[1], sys.argv[2], " ".join(sys.argv[3:])
    fn = {"oa": oa, "arxiv": arxiv, "s2": s2}[src]
    res = fn(q)
    with open(outf, "a") as f:
        for r in res:
            r["_q"] = q
            r["_src"] = src
            f.write(json.dumps(r) + "\n")
    for r in res:
        print(f"[{r.get('year')}] {r.get('title')} | {', '.join(r.get('authors') or [])[:60]} | {r.get('venue') or ''} | cit={r.get('cited')}")
