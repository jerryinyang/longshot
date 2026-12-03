import json, sys, time, urllib.parse, urllib.request, re
for line in open(sys.argv[1]):
    s=line.strip()
    if not s: continue
    url="https://api.crossref.org/works?query.bibliographic="+urllib.parse.quote(s)+"&rows=2&select=DOI,title,author,issued,container-title,abstract,is-referenced-by-count"
    try:
        d=json.load(urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"lit-review-script"}),timeout=60))
    except Exception as e:
        print("ERR",s,e); continue
    for it in d["message"]["items"]:
        au=", ".join(a.get("family","") for a in it.get("author",[])[:3])
        yr=((it.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        ab=re.sub("<[^>]+>","",it.get("abstract","") or "")[:700]
        print(f"{s[:28]} || {yr} | {(it.get('title') or [''])[0]} | {au} | {(it.get('container-title') or [''])[0]} | {it['DOI']} | c={it.get('is-referenced-by-count')} | {ab}")
    time.sleep(0.5)
