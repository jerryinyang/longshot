"""Convert arXiv HTML (untrusted) to plain text, keeping math alttext. Usage: python3 -I html2txt.py in.html out.txt"""
import re, html, sys
s = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
s = re.sub(r'<math[^>]*alttext="([^"]*)"[^>]*>.*?</math>', lambda m: " " + m.group(1) + " ", s, flags=re.S)
s = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', s, flags=re.S)
t = html.unescape(re.sub('<[^>]+>', ' ', s)); t = re.sub(r'\s+', ' ', t)
open(sys.argv[2], 'w').write(t); print(len(t))
