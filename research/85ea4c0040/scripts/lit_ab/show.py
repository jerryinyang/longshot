"""Print stored records whose title matches any given substring (case-insensitive).
Usage: python3 -I show.py <jsonl> <substr> [<substr> ...]
"""
import json, sys

path, subs = sys.argv[1], [s.lower() for s in sys.argv[2:]]
seen = set()
for line in open(path):
    r = json.loads(line)
    t = (r.get("title") or "")
    key = (t.lower(), r.get("venue"))
    if key in seen:
        continue
    if any(s in t.lower() for s in subs):
        seen.add(key)
        print("TITLE:", t, "|", r.get("year"), "|", ", ".join(r.get("authors") or []), "|", r.get("venue"))
        print("DOI:", r.get("doi"), "| OA:", r.get("oa_url"), "| ID:", r.get("id"))
        print("ABS:", (r.get("abstract") or "")[:1400])
        print()
