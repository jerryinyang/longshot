"""Look up works by DOI on OpenAlex; append compact records to a jsonl and print summary.
Usage: python3 -I doi.py <outfile> <doi> [<doi> ...]
"""
import json, sys, urllib.request, urllib.parse

UA = {"User-Agent": "lit-review-script/0.1"}


def inv(ii):
    if not ii:
        return ""
    pos = {}
    for w, idx in ii.items():
        for i in idx:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


out = open(sys.argv[1], "a")
for d in sys.argv[2:]:
    url = "https://api.openalex.org/works/https://doi.org/" + urllib.parse.quote(d, safe="/")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            w = json.loads(r.read())
    except Exception as ex:
        print("FAIL", d, ex)
        continue
    loc = w.get("primary_location") or {}
    rec = {
        "doi": w.get("doi"), "title": w.get("title"), "year": w.get("publication_year"),
        "authors": [a["author"]["display_name"] for a in w.get("authorships", [])][:6],
        "venue": (loc.get("source") or {}).get("display_name"),
        "oa_url": (w.get("open_access") or {}).get("oa_url"),
        "cited": w.get("cited_by_count"), "abstract": inv(w.get("abstract_inverted_index"))[:1500],
    }
    out.write(json.dumps(rec) + "\n")
    print(f"OK {d} | {rec['year']} | {rec['title']} | {', '.join(rec['authors'])} | {rec['venue']} | OA={rec['oa_url']} | abs={len(rec['abstract'])}")
