#!/usr/bin/env python3
"""Search Semantic Scholar (fallback Crossref) for each query line; append compact JSONL.
Usage: python3 -I s2_search.py queries.txt out.jsonl [limit]
"""
import json, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "lit-review-script"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def s2(qs, lim):
    url = ("https://api.semanticscholar.org/graph/v1/paper/search?query=" + urllib.parse.quote(qs)
           + f"&limit={lim}&fields=title,year,authors,venue,externalIds,abstract,openAccessPdf,citationCount,tldr")
    for attempt in range(4):
        try:
            d = get(url)
            out = []
            for p in d.get("data", []) or []:
                ext = p.get("externalIds") or {}
                out.append({
                    "src": "s2", "query": qs, "title": p.get("title"), "year": p.get("year"),
                    "authors": [a.get("name") for a in (p.get("authors") or [])][:6],
                    "venue": p.get("venue"), "doi": ext.get("DOI"), "arxiv": ext.get("ArXiv"),
                    "ssrn": None,
                    "oa_url": (p.get("openAccessPdf") or {}).get("url"),
                    "cites": p.get("citationCount"),
                    "abstract": (p.get("abstract") or "")[:1500],
                    "tldr": ((p.get("tldr") or {}).get("text") or ""),
                })
            return out
        except Exception as e:
            time.sleep(4 * (attempt + 1))
    return None

def crossref(qs, lim):
    url = ("https://api.crossref.org/works?query.bibliographic=" + urllib.parse.quote(qs)
           + f"&rows={lim}&select=DOI,title,author,issued,container-title,abstract,is-referenced-by-count")
    d = get(url)
    out = []
    for it in d.get("message", {}).get("items", []):
        out.append({
            "src": "crossref", "query": qs, "title": (it.get("title") or [None])[0],
            "year": ((it.get("issued") or {}).get("date-parts") or [[None]])[0][0],
            "authors": [f"{a.get('given','')} {a.get('family','')}".strip() for a in it.get("author", [])][:6],
            "venue": (it.get("container-title") or [None])[0], "doi": it.get("DOI"),
            "oa_url": None, "cites": it.get("is-referenced-by-count"),
            "abstract": (it.get("abstract") or "")[:1500],
        })
    return out

def main():
    qf, outf = sys.argv[1], sys.argv[2]
    lim = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    with open(qf) as f, open(outf, "a") as o:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            res = s2(s, lim)
            if res is None:
                try:
                    res = crossref(s, lim)
                except Exception as e:
                    print("ERR", s, e, file=sys.stderr); res = []
            for r in res:
                o.write(json.dumps(r) + "\n")
            time.sleep(1.5)

if __name__ == "__main__":
    main()
