"""Add internships for every major from coawp.com to internships.json.

Usage: python3 -I merge_sources.py internships.json coawp_listings.json

internships.json comes from build_data.py (SimplifyJobs, mostly tech).
coawp_listings.json is https://raw.githubusercontent.com/coawp-com/US-Internships-2027/main/listings.json
(CC BY 4.0, coawp.com), which covers business, finance, marketing, engineering, science and more.
Rows: [company, role, locations, category, flags, url, host, age, extra]
extra holds m (work mode: o on site, h hybrid, r remote), maj (majors), gy (graduation years), and k, t and ns (kind of job
and term, see job_kind.py).
"""
import json
import os
import re
import sys
from datetime import date
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from job_kind import kind_in_list, slot, wanted  # noqa: E402
from scout_lib import age_text, company_key, title_words, url_key  # noqa: E402

path, coawp = sys.argv[1], sys.argv[2]
data = json.load(open(path, encoding="utf-8"))
rows = data["rows"]

CAT = {
    "software_engineering": "swe", "ai_ml": "data", "data_analytics": "data",
    "cybersecurity": "it", "it_infrastructure": "it", "design": "pm", "product_project": "pm",
    "quantitative_finance": "quant", "engineering": "eng",
    "business_operations": "biz", "consulting_strategy": "biz", "marketing_communications": "mkt",
    "sales_business_development": "sales", "human_resources": "hr",
    "accounting": "fin", "banking_advisory": "fin", "capital_markets": "fin", "corporate_finance": "fin",
    "investments": "fin", "risk_compliance": "fin", "actuarial_insurance": "fin",
    "science_research": "sci", "healthcare": "sci", "legal": "law", "education": "other", "other": "other",
}
HW = re.compile(r"asic|fpga|chip|silicon|semiconductor|embedded|firmware|pcb|hardware|rf |analog|verification", re.I)
TYPE = {"co_op": "c", "student_job": "p"}
MODE = {"hybrid": "h", "remote": "r", "onsite": "o"}


def title_key(company, title, extra=None):
    return company_key(company), title_words(title), slot(extra)


seen_url = {url_key(r[5]) for r in rows}
seen_title = set()
for r in rows:  # SimplifyJobs' Summer 2027 page
    while len(r) < 9:
        r.append(None)
    k = kind_in_list(r[1]) or "i"
    r[8] = {**(r[8] or {}), "k": k} if k != "i" else r[8]
    seen_title.add(title_key(r[0], r[1], r[8]))
    if any(re.search(r"remote", l, re.I) for l in r[2]):
        r[8] = {**(r[8] or {}), "m": "r"}

today = date.today()
added = other_term = 0
mine = {}
for x in json.load(open(coawp, encoding="utf-8")):
    url = x.get("apply_url") or ""
    if not url.startswith("https://") or not x.get("title") or not x.get("company"):
        continue
    x["title"] = x["title"].strip(" ,-") or "Intern"
    k = kind_in_list(x["title"])
    if k and x.get("type") in TYPE and TYPE[x["type"]] not in k:
        k = TYPE[x["type"]] + (k if k != "i" else "")
    keep = wanted(x["title"], today, x.get("terms"), k)
    if keep is None:  # Fall 2026 and other terms already gone
        other_term += 1
        continue
    tk = title_key(x["company"], x["title"], keep)
    if tk in mine:  # same internship posted in another city: add the city
        r = mine[tk]
        r[2] += [l for l in (x.get("locations") or []) if l not in r[2]]
        continue
    if url_key(url) in seen_url or tk in seen_title:
        continue
    cat = CAT.get(x.get("category"), "other")
    if cat == "eng" and HW.search(x["title"]):
        cat = "hw"
    try:
        age = age_text(date.fromisoformat(x.get("posted", "")), today)
    except ValueError:
        age = ""
    flags = "g" if re.search(r"\b(phd|master'?s|mba)\b", x["title"], re.I) else ""
    extra = dict(keep)
    if MODE.get(x.get("work_mode")):
        extra["m"] = MODE[x["work_mode"]]
    majors = [m for m in x.get("majors", []) if m != "any"]
    if majors:
        extra["maj"] = majors
    rows.append([x["company"], x["title"], x.get("locations") or ["United States"], cat, flags, url,
                 urlparse(url).netloc.lower(), age, extra or None])
    mine[tk] = rows[-1]
    seen_url.add(url_key(url))
    seen_title.add(tk)
    added += 1

data["source"] = "SimplifyJobs/Summer2027-Internships and coawp.com (CC BY 4.0)"
json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"added {added} roles from coawp.com; {len(rows)} in all; left out {other_term} for terms already gone")
