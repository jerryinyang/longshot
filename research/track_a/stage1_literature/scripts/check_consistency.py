"""Programmatic consistency checks for Track A Stage 1 deliverables.
1. Every count table in README.md and literature_matrix.md equals the counts recomputed from literature_matrix.csv.
2. Every bracketed source id [some_id] in the markdown deliverables exists in the CSV.
3. 'Carried ... N; new ... M' statements match.
4. Hypothesis / trap counts stated in README match hypotheses.md / trap_regime_taxonomy.md.
Run: python3 -I check_consistency.py   (exit code 1 on any mismatch)
"""
import csv, collections, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
rows = list(csv.DictReader(open(os.path.join(ROOT, "literature_matrix.csv"))))
ids = {r["id"] for r in rows}
errs = []
N = len(rows)
cnt = {f: collections.Counter(r[f] for r in rows) for f in ("pillar", "source_tier", "evidence_depth", "sign_for_favorite_buyer", "relevance_to")}
carried = sum(1 for r in rows if r["carried_from"])

readme = open(os.path.join(ROOT, "README.md")).read()
mmd = open(os.path.join(ROOT, "literature_matrix.md")).read()

# README single-field tables: rows '| key | n |' following a header whose first cell contains the field name
for field, c in cnt.items():
    m = re.search(r"\| " + re.escape(field) + r"[^|]*\| n \|\n\|---\|---\|\n((?:\|[^\n]*\n)+)", readme)
    if not m:
        errs.append(f"README: table for {field} not found"); continue
    for line in m.group(1).strip().split("\n"):
        k, v = [x.strip().strip("*") for x in line.strip("|").split("|")]
        if k == "total":
            if int(v) != N: errs.append(f"README {field} total {v} != {N}")
        elif c.get(k) != int(v):
            errs.append(f"README {field}={k}: {v} != {c.get(k)}")
# README cross tables
for f1, f2, title in (("pillar", "source_tier", "pillar x tier"), ("pillar", "evidence_depth", "pillar x depth")):
    m = re.search(r"\| " + re.escape(title) + r" \|([^\n]*)\n\|[-|]+\n((?:\|[^\n]*\n)+)", readme)
    if not m: errs.append(f"README cross table {title} missing"); continue
    cols = [x.strip() for x in m.group(1).strip().strip("|").split("|")][:-1]
    cc = collections.Counter((r[f1], r[f2]) for r in rows)
    for line in m.group(2).strip().split("\n"):
        cells = [x.strip() for x in line.strip("|").split("|")]
        a, vals, tot = cells[0], cells[1:-1], cells[-1]
        for b, v in zip(cols, vals):
            if cc[(a, b)] != int(v): errs.append(f"README {title} {a}/{b}: {v} != {cc[(a,b)]}")
        if sum(cc[(a, b)] for b in cols) != int(tot): errs.append(f"README {title} row total {a}")
for pat, val in ((r"N = (\d+)\)", N), (r"Carried from 85ea4c0040: \*\*(\d+)\*\*", carried), (r"new: \*\*(\d+)\*\*", N - carried)):
    m = re.search(pat, readme)
    if not m or int(m.group(1)) != val: errs.append(f"README statement {pat} -> {m.group(1) if m else None} != {val}")
m = re.search(r", and (\d+) relevant rows were carried", readme)
if not m or int(m.group(1)) != carried: errs.append("README 'rows were carried' count mismatch")

# literature_matrix.md
m = re.search(r"literature_matrix.csv` \((\d+) sources\)", mmd)
if not m or int(m.group(1)) != N: errs.append("matrix.md N mismatch")
m = re.search(r"Carried from 85ea4c0040: (\d+); new in this review: (\d+)", mmd)
if not m or (int(m.group(1)), int(m.group(2))) != (carried, N - carried): errs.append("matrix.md carried/new mismatch")
for pl, title in (("A", "Pillar A"), ("B", "Pillar B"), ("C", "Pillar C")):
    m = re.search(re.escape(title) + r"[^\n]*\((\d+)\)", mmd)
    if not m or int(m.group(1)) != cnt["pillar"][pl]: errs.append(f"matrix.md {title} count mismatch")
# 4-way count table in matrix.md
tab = re.search(r"\| pillar \| n \|[^\n]*\n\|[-|]+\n((?:\|[^\n]*\n)+)", mmd).group(1)
for line in tab.strip().split("\n"):
    cells = [x.strip() for x in line.strip("|").split("|")]
    for (k, v), field in zip([(cells[0], cells[1]), (cells[3], cells[4]), (cells[6], cells[7]), (cells[9], cells[10])],
                             ("pillar", "source_tier", "evidence_depth", "sign_for_favorite_buyer")):
        if k and v and cnt[field].get(k) != int(v): errs.append(f"matrix.md {field}={k}: {v} != {cnt[field].get(k)}")
# table rows in matrix.md == CSV rows
md_ids = re.findall(r"^\| `([a-z0-9_]+)` \|", mmd, re.M)
if collections.Counter(md_ids) != collections.Counter(r["id"] for r in rows): errs.append("matrix.md row ids != CSV ids")

# bracketed ids in deliverables
for fn in ("trap_regime_taxonomy.md", "hypotheses.md", "parlay_math.md", "README.md"):
    t = open(os.path.join(ROOT, fn)).read()
    for grp in re.findall(r"\[([a-z0-9_;\s]+)\]", t):
        for i in [x.strip() for x in grp.split(";")]:
            if re.fullmatch(r"[a-z][a-z0-9_]*_[a-z0-9_]+", i) and i not in ids:
                errs.append(f"{fn}: unknown source id [{i}]")

# hypothesis / trap counts
hyp = open(os.path.join(ROOT, "hypotheses.md")).read()
na1 = len(set(re.findall(r"\*\*H-A1-(\d+)\*\*", hyp))); na2 = len(set(re.findall(r"\*\*H-A2-(\d+)\*\*", hyp)))
m = re.search(r"(\d+) A1 and (\d+) A2 testable", readme)
if not m or (int(m.group(1)), int(m.group(2))) != (na1, na2): errs.append(f"README hypothesis counts != {na1},{na2}")
tax = open(os.path.join(ROOT, "trap_regime_taxonomy.md")).read()
nt = max(int(x) for x in re.findall(r"\*\*T(\d+)\*\*", tax)); npr = max(int(x) for x in re.findall(r"\*\*P(\d+)\*\*", tax))
m = re.search(r"traps T1-T(\d+) and candidate positive-EV regimes P1-P(\d+)", readme)
if not m or (int(m.group(1)), int(m.group(2))) != (nt, npr): errs.append("README T/P counts mismatch")

print(f"rows={N} carried={carried} pillar={dict(cnt['pillar'])} tier={dict(cnt['source_tier'])} depth={dict(cnt['evidence_depth'])} H-A1={na1} H-A2={na2} T={nt} P={npr}")
if errs:
    print("MISMATCHES:"); [print(" -", e) for e in errs]; sys.exit(1)
print("ALL CONSISTENCY CHECKS PASSED")
