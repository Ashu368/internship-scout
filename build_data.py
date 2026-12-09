"""Build internships.json for Internship Scout from the SimplifyJobs Summer 2027 list.

Usage: python3 -I build_data.py README.md internships.json
Get README.md from
https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/README.md
"""
import html
import json
import re
import sys
from datetime import date
from urllib.parse import urlparse

src, out = sys.argv[1], sys.argv[2]
text = open(src, encoding="utf-8").read()

CATS = {"Software": "swe", "Product": "pm", "Data Science": "data", "Quantitative": "quant", "Hardware": "hw"}


def clean(s):
    s = re.sub(r"<summary>.*?</summary>", "", s, flags=re.S)
    s = re.sub(r"<br\s*/?>", "|", s)
    s = re.sub(r"<.*?>", "", s)
    return html.unescape(s).strip()


rows, section, last = [], "", ""
for m in re.finditer(r"(^##+ [^\n]*$)|(<tr>.*?</tr>)", text, re.S | re.M):
    if m.group(1):
        h = m.group(1)
        section = next((v for k, v in CATS.items() if k in h), section)
        continue
    tds = re.findall(r"<td.*?>(.*?)</td>", m.group(2), re.S)
    if len(tds) < 4 or not section:
        continue
    company = clean(tds[0]).replace("🔥", "").strip()
    if company.startswith("↳") or not company:
        company = last
    else:
        last = company
    role_raw = clean(tds[1])
    flags = "".join(f for f, e in (("g", "🎓"), ("c", "🇺🇸"), ("n", "🛂")) if e in role_raw)
    if "🔥" in tds[0]:
        flags += "f"
    role = re.sub(r"[🎓🇺🛂🔒🔥]", "", role_raw).strip()
    locs = [l.strip() for l in clean(tds[2]).split("|") if l.strip()]
    links = re.findall(r'href="(https://[^"]+)"', tds[3])
    if not links or "🔒" in tds[3]:
        continue
    url = links[0].split("?utm_source")[0]
    host = urlparse(url).netloc.lower()
    age = clean(tds[4]) if len(tds) > 4 else ""
    rows.append([company, role, locs, section, flags, url, host, age])

json.dump({"updated": date.today().isoformat(), "source": "SimplifyJobs/Summer2027-Internships", "rows": rows},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(rows), "roles")
