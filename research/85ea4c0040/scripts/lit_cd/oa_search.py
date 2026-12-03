#!/usr/bin/env python3
"""Query OpenAlex for a list of search strings; write compact JSONL of results.
Usage: python3 -I oa_search.py queries.txt out.jsonl [per_page]
"""
import json, sys, time, urllib.parse, urllib.request

def recon(inv):
    if not inv:
        return ""
    pos = {}
    for w, idxs in inv.items():
        for i in idxs:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))

def q(search, per_page):
    url = ("https://api.openalex.org/works?search=" + urllib.parse.quote(search)
           + f"&per-page={per_page}&select=id,doi,title,publication_year,authorships,primary_location,open_access,abstract_inverted_index,cited_by_count,type")
    req = urllib.request.Request(url, headers={"User-Agent": "lit-review-script"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def main():
    qfile, out = sys.argv[1], sys.argv[2]
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    with open(qfile) as f, open(out, "a") as o:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            try:
                d = q(s, per)
            except Exception as e:
                print("ERR", s, e, file=sys.stderr); continue
            for w in d.get("results", []):
                loc = w.get("primary_location") or {}
                src = (loc.get("source") or {})
                rec = {
                    "query": s,
                    "title": w.get("title"),
                    "year": w.get("publication_year"),
                    "authors": [a["author"]["display_name"] for a in w.get("authorships", [])][:6],
                    "venue": src.get("display_name"),
                    "doi": w.get("doi"),
                    "oa_url": (w.get("open_access") or {}).get("oa_url"),
                    "cites": w.get("cited_by_count"),
                    "abstract": recon(w.get("abstract_inverted_index"))[:1500],
                }
                o.write(json.dumps(rec) + "\n")
            time.sleep(1.2)

if __name__ == "__main__":
    main()
