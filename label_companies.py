"""Tidy the list and label the employers: top companies, well known ones and startups.

Usage: python3 -I label_companies.py internships.json [yc_companies.json]

* gives each employer one name (LLNL and Lawrence Livermore National Laboratory are the same place) and each city one spelling
* folds together the same role listed twice in the same city
* adds "companies" to the file: {name: {t: 3 top or 2 well known, s: startup sector, hot: 1 sought after startup, yc: Y Combinator batch}}
  from companies.json, plus Y Combinator's public company directory for young companies that file does not know
  (https://github.com/yc-oss/api). A company is matched to the directory only when its job board or website
  address agrees as well as its name, because many companies share short names.
"""
import json
import os
import re
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from job_kind import slot  # noqa: E402
from scout_lib import Companies, board_of, city_list, company_key, settle_cat, tidy_loc, title_words  # noqa: E402

YC_SECTOR = {"B2B": "Business software", "Consumer": "Consumer", "Fintech": "Fintech", "Healthcare": "Health and bio", "Industrials": "Industry and hardware",
             "Education": "Education", "Real Estate and Construction": "Real estate and construction", "Government": "Government"}


# hiring systems young companies do not use: mosaic.wd5.myworkdayjobs.com is the fertilizer maker, not the startup
BIG_COMPANY = re.compile(r"myworkday|icims|oraclecloud|successfactors|taleo|avature|ultipro|brassring|dayforce|eightfold|jibeapply|phenom")


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def web_name(url):
    """'https://www.shieldai.com/jobs' -> 'shieldai'"""
    host = re.sub(r"^(www|careers|jobs|join|apply)\.", "", urlparse(url or "").netloc.lower())
    return squash(host.split(".")[0])


def addresses(url):
    """What a posting's address says about who posted it: the board name, or the website's own name."""
    if BIG_COMPANY.search(url):
        return set()
    b = board_of(url)
    if b:
        return {squash(b[1])}
    p = urlparse(url)
    return {web_name(url)} | {squash(x) for x in p.path.split("/")[1:3]}


def yc_index(path):
    try:
        companies = json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}
    out = {}
    for y in companies:
        if y.get("status") == "Active" and (y.get("team_size") or 0) <= 2000:
            out.setdefault(company_key(y["name"]), []).append(y)
    return out


def yc_match(name, urls, index):
    seen = set().union(*(addresses(u) for u in urls))
    for y in index.get(company_key(name), []):
        ids = {squash(y.get("slug")), web_name(y.get("website")), squash(y["name"])} - {""}
        site = web_name(y.get("website"))
        # a short common word (Moss, Apex, Talos) needs the exact website name, not just the word
        if site and (site in seen or squash(y.get("website", "").split("//")[-1].strip("/").replace("www.", "")) in seen):
            if len(site) >= 6 or site != squash(name) or any(len(i) >= 6 for i in ids & seen):
                return y
    return None


def batch(y):
    m = re.match(r"(\w)\w* 20(\d\d)$", y.get("batch") or "")
    if not m:
        return ""
    return ("F" if y["batch"].startswith("Fall") else "X" if y["batch"].startswith("Spring") else m[1]) + m[2]


def fold(rows):
    """One row per company, title and city."""
    out, by = [], {}
    for r in rows:
        key = company_key(r[0]), title_words(r[1]), "g" in r[4], slot(r[8])
        twin = next((t for t in by.get(key, []) if set(t[2]) & set(r[2])), None)
        if twin is None:
            by.setdefault(key, []).append(r)
            out.append(r)
            continue
        twin[2] += [l for l in r[2] if l not in twin[2]]
        extra = {**(r[8] or {}), **(twin[8] or {})}
        if twin[8] and r[8] and "ns" not in twin[8] and "t" not in twin[8]:
            extra.pop("t", None)  # the first listing is for the main term
        if not ((r[8] or {}).get("ns") and (twin[8] or {}).get("ns")):
            extra.pop("ns", None)  # one of the two listings does state the season
        twin[8] = extra or None
        twin[4] = "".join(dict.fromkeys(twin[4] + r[4]))
        if not twin[7]:
            twin[7] = r[7]
    return out


def main():
    path = sys.argv[1]
    data = json.load(open(path, encoding="utf-8"))
    known, yc = Companies(), yc_index(sys.argv[2] if len(sys.argv) > 2 else "")
    names, urls = {}, {}
    for r in data["rows"]:
        while len(r) < 9:
            r.append(None)
        c = known.get(r[0])
        # one spelling per employer: the one in companies.json, or else the first one seen
        r[0] = c["name"] if c else names.setdefault(company_key(r[0]), r[0].strip())
        r[2] = list(dict.fromkeys(p for l in r[2] for p in city_list(l) or [tidy_loc(l)]))
        r[3] = settle_cat(r[1], r[3])
        urls.setdefault(r[0], []).append(r[5])
    before = len(data["rows"])
    data["rows"] = fold(data["rows"])
    labels = {}
    for name in dict.fromkeys(r[0] for r in data["rows"]):
        c = known.get(name)
        label = {k: v for k, v in (c or {}).items() if k != "name"}
        y = yc_match(name, urls[name], yc) if not c or c.get("s") else None
        if y:
            label.setdefault("s", YC_SECTOR.get(y.get("industry"), "Startup"))
            if batch(y):
                label["yc"] = batch(y)
        if label:
            labels[name] = label
    data["companies"] = labels
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    roles = lambda test: sum(1 for r in data["rows"] if test(labels.get(r[0], {})))
    print(f"folded {before - len(data['rows'])} repeats; {roles(lambda c: c.get('t') == 3)} roles at top companies, "
          f"{roles(lambda c: c.get('s'))} at startups, {roles(lambda c: c.get('t') == 2)} at well known employers")


if __name__ == "__main__":
    main()
