"""Crossref bibliographic search. Prints top hits per query and appends to jsonl.
Usage: python3 -I crossref.py <outfile> "<query1>" ["<query2>" ...]
"""
import json, sys, urllib.request, urllib.parse, re

UA = {"User-Agent": "lit-review-script/0.1"}
out = open(sys.argv[1], "a")
for q in sys.argv[2:]:
    url = "https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(q)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            items = json.loads(r.read())["message"]["items"]
    except Exception as ex:
        print("FAIL", q, ex)
        continue
    print("==", q)
    for it in items:
        title = (it.get("title") or [""])[0]
        yr = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
        au = ", ".join(f"{a.get('given','')} {a.get('family','')}".strip() for a in it.get("author", [])[:4])
        venue = (it.get("container-title") or [""])[0]
        absr = re.sub("<[^>]+>", "", it.get("abstract", "") or "")[:1200]
        rec = {"q": q, "title": title, "year": yr, "authors": au, "venue": venue, "doi": it.get("DOI"), "abstract": absr}
        out.write(json.dumps(rec) + "\n")
        print(f"   {yr} | {title} | {au} | {venue} | doi:{it.get('DOI')} | abs={len(absr)}")
