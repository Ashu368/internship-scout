"""Add more Summer 2027 internships to internships.json from three more places.

Usage: python3 -I add_sources.py internships.json simplify.json vansh.json [report.json] [new_grad.json] [previous_internships.json]

1. SimplifyJobs' full data file. The README that build_data.py reads shows only part of it.
   https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json
2. vanshb03/Summer2027-Internships, another student run list. Its links go through a short link
   service, so each one is followed to the company's own posting first; links that do not lead
   to a company page are skipped.
   https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/dev/.github/scripts/listings.json
3. Employers' own job boards, read through the public listing each careers page uses:
   * every Greenhouse, Lever, Ashby and SmartRecruiters board that has ever appeared in the internship
     list or in SimplifyJobs' new grad list (about 2,000, most of them startups), plus the boards named
     in companies.json. This finds an internship even when no student list has it yet.
   * Workday boards of every employer in the list, and of the top and well known ones from the wider
     lists. Workday is slow, so top companies go first, then the boards that have waited longest.
     Roles found earlier on a board that was not reached this time are kept for up to 14 days.

Every added row links straight to the employer's posting. check_open.py runs after this and drops
closed ones and reads each posting for citizenship, sponsorship and graduation year.
Any input file may be missing or empty; that source is then skipped.
"""
import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from job_kind import MAIN, SEASONS, kind_in_list, kinds, slot, terms_in, wanted  # noqa: E402
from scout_lib import NOT_US, Companies, age_text, board_of, company_key, title_words, us_loc, us_locs, url_key  # noqa: E402

path, simplify_path, vansh_path = sys.argv[1], sys.argv[2], sys.argv[3]
report_path = sys.argv[4] if len(sys.argv) > 4 else None
newgrad_path = sys.argv[5] if len(sys.argv) > 5 else ""
previous_path = sys.argv[6] if len(sys.argv) > 6 else ""
companies = Companies()
data = json.load(open(path, encoding="utf-8"))
rows = data["rows"]
TODAY = date.today()
START = time.time()
BUDGET = int(os.environ.get("SCOUT_BUDGET", 1200))  # seconds for the job board crawl
KEEP_DAYS = 14  # how long a role found on a board stays when that board has not been reached again

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
_CA = next((f for f in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt") if os.path.exists(f)), None)
CTX = ssl.create_default_context(cafile=_CA) if _CA else ssl.create_default_context()
WORKDAY = threading.Semaphore(6)


def fetch(url, data=None, accept="application/json"):
    """Return parsed JSON, or None."""
    headers = {"User-Agent": UA, "Accept": accept}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    wd = "myworkdayjobs.com" in url
    for attempt in range(3):
        if time.time() - START > BUDGET + 120:
            return None
        try:
            if wd:
                WORKDAY.acquire()
            req = urllib.request.Request(url, headers=headers, data=data)
            with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
                return json.loads(r.read(60_000_000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 2:
                time.sleep(4 * 2 ** attempt)
                continue
            return None
        except Exception:
            return None
        finally:
            if wd:
                time.sleep(0.25)
                WORKDAY.release()
    return None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=CTX))


def resolve(url):
    """Follow a short link one step at a time until it reaches a page that is not a redirect."""
    for _ in range(4):
        if time.time() - START > 360:  # five or six minutes for all of them
            return None
        try:
            OPENER.open(urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA}), timeout=10)
            return url
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location")
            if e.code in (301, 302, 303, 307, 308) and loc:
                url = urljoin(url, loc)
                continue
            return url if e.code in (403, 405) else None
        except Exception:
            return None
    return url


# ---------- shared helpers ----------
def title_key(company, title, extra=None):
    return company_key(company), title_words(title), slot(extra)


HW = re.compile(r"asic|fpga|chip|silicon|semiconductor|embedded|firmware|pcb|hardware|\brf\b|analog|verification|electrical", re.I)
CATS = [
    ("quant", r"quant|trading|trader"),
    ("data", r"\bdata\b|machine learning|\bml\b|\bai\b|analytics|artificial intelligence"),
    ("swe", r"software|developer|\bswe\b|full ?stack|back ?end|front ?end|devops|mobile|web dev|site reliability"),
    ("it", r"cyber|security|information technology|\bit\b|network|help ?desk|systems admin"),
    ("hw", HW.pattern),
    ("pm", r"product manag|program manag|\bux\b|user experience|product design"),
    ("eng", r"engineer|mechanical|civil|chemical|manufactur|process|industrial|aerospace|structural|environmental|quality|reliability"),
    ("fin", r"financ|accounting|audit|\btax\b|treasury|investment|banking|wealth|actuar|underwrit|\brisk\b|capital|fp&a|summer analyst|credit|asset management"),
    ("mkt", r"marketing|brand|communications|social media|content|public relations|\bpr\b|creative|media|events?\b|design|production|campaign|editorial|journalis|growth"),
    ("sales", r"\bsales\b|business development|account (executive|manag)"),
    ("hr", r"human resources|\bhr\b|talent|recruit|people (operations|team)"),
    ("sci", r"research|scientist|\blab\b|clinical|chemist|biolog|r&d|pharma|health|patholog|histo|medical|biomed|nurs|patient|physics|material|science"),
    ("law", r"legal|\blaw\b|paralegal|compliance|regulatory"),
    ("biz", r"operations|strategy|consult|supply chain|logistics|procurement|business|analyst|policy|government|accounts|partnership|customer|program|project|planning|admin"),
]
CATS = [(c, re.compile(p, re.I)) for c, p in CATS]


def cat_of(title):
    return next((c for c, p in CATS if p.search(title)), "other")


def grad_flag(title):
    return "g" if re.search(r"\b(phd|ph\.d|master'?s|mba|graduate student)\b", title, re.I) else ""


seen_url = {url_key(r[5]) for r in rows}
seen_title = {title_key(r[0], r[1], r[8] if len(r) > 8 else None) for r in rows}
added = Counter()
mine = {}


def add(company, title, locs, cat, flags, url, posted=None, extra=None, source=""):
    locs = [l for l in dict.fromkeys(locs) if l]
    if not company or not title or not url.startswith("https://") or not locs:
        return
    if all(l == "Remote in USA" for l in locs) and NOT_US.search(title):  # "Talent Intern - Remote Europe"
        return
    tk = title_key(company, title, extra)
    if tk in mine:  # same internship posted in another city: add the city
        mine[tk][2] += [l for l in locs if l not in mine[tk][2]]
        return
    if url_key(url) in seen_url or tk in seen_title:
        return
    ex = dict(extra or {})
    if any(re.search(r"remote", l, re.I) for l in locs):
        ex.setdefault("m", "r")
    row = [company, title, locs, cat, flags, url, urlparse(url).netloc.lower(), posted if isinstance(posted, str) else age_text(posted, TODAY), ex or None]
    rows.append(row)
    mine[tk] = row
    seen_url.add(url_key(url))
    seen_title.add(tk)
    added[source] += 1


def load(p):
    try:
        x = json.load(open(p, encoding="utf-8"))
        return x if isinstance(x, list) else []
    except Exception:
        return []


def from_ts(ts):
    try:
        return datetime.fromtimestamp(int(ts), timezone.utc).date()
    except Exception:
        return None


SIMPLIFY_CAT = {"Software": "swe", "Software Engineering": "swe", "AI/ML/Data": "data", "Data Science, AI & Machine Learning": "data",
                "Hardware": "hw", "Product": "pm", "Product Management": "pm", "Quant": "quant"}
FAANG = re.compile(r"^(google|alphabet|meta|apple|amazon|netflix|microsoft|nvidia)$", re.I)


def list_flags(x):
    f = ""
    s = x.get("sponsorship") or ""
    if "Citizenship" in s:
        f += "c"
    if "Does Not Offer" in s:
        f += "n"
    degrees = x.get("degrees") or []
    if degrees and "Bachelor's" not in degrees and "Associate's" not in degrees:
        f += "g"
    else:
        f += grad_flag(x.get("title", ""))
    if FAANG.match(x.get("company_name", "")):
        f += "f"
    return "".join(dict.fromkeys(f))


# ---------- 1. SimplifyJobs data file ----------
for x in load(simplify_path):
    if not x.get("active") or not x.get("is_visible", True):
        continue
    # Many employers (Meta, most startups) do not state a season. Those come tagged N/A: keep the recent ones.
    title, posted = x.get("title", ""), from_ts(x.get("date_posted"))
    keep = wanted(title, TODAY, [t for t in x.get("terms") or [] if t != "N/A"], kind_in_list(title))
    if keep is None or ("ns" in keep and not (posted and TODAY - posted <= timedelta(days=150))):
        continue
    locs = [l for l in (us_loc(l) for l in x.get("locations") or []) if l]
    if not locs:
        continue
    add(x.get("company_name", ""), x.get("title", ""), locs, SIMPLIFY_CAT.get(x.get("category")) or cat_of(x.get("title", "")),
        list_flags(x), x.get("url", ""), posted, keep, source="SimplifyJobs data file")

# ---------- 1b. SimplifyJobs' new graduate list: full time jobs ----------
for x in load(newgrad_path):
    posted = from_ts(x.get("date_posted"))
    if not x.get("active") or not x.get("is_visible", True) or not posted or TODAY - posted > timedelta(days=120):
        continue
    title, locs = x.get("title", ""), [l for l in (us_loc(l) for l in x.get("locations") or []) if l]
    if locs and wanted(title, TODAY, None, "n"):
        add(x.get("company_name", ""), title, locs, SIMPLIFY_CAT.get(x.get("category")) or cat_of(title), list_flags(x), x.get("url", ""), posted,
            {"k": "n"}, source="SimplifyJobs new graduate list")

# ---------- 2. vanshb03 list, links followed to the company page ----------
todo = []
for x in load(vansh_path):
    if not x.get("active") or not x.get("is_visible", True) or x.get("season") not in SEASONS:
        continue
    # this list gives the season without the year, so an old posting for a season other than summer is for one already gone
    posted, title = from_ts(x.get("date_posted")), x.get("title", "")
    if x["season"] != "Summer" and not (posted and TODAY - posted <= timedelta(days=120)):
        continue
    keep = wanted(title, TODAY, [MAIN] if x["season"] == "Summer" else terms_in(title, TODAY) or terms_in(x["season"], TODAY), kind_in_list(title))
    if keep is None:
        continue
    locs = [us_loc(l) for l in x.get("locations") or []]
    locs = [l for l in locs if l]
    if not locs or title_key(x.get("company_name", ""), title, keep) in seen_title:
        continue
    todo.append((x, locs, keep))
todo.sort(key=lambda t: t[0]["season"] != "Summer")  # following links has a time limit
with ThreadPoolExecutor(12) as ex:
    real = list(ex.map(lambda t: resolve(t[0].get("url", "")), todo))
for (x, locs, keep), url in zip(todo, real):
    if url and url.startswith("https://") and "vansh" not in urlparse(url).netloc:
        add(x.get("company_name", ""), x.get("title", ""), locs, cat_of(x.get("title", "")), list_flags(x), url,
            from_ts(x.get("date_posted")), keep, source="vanshb03 list")

# ---------- 3. employers' own job boards ----------
boards = defaultdict(Counter)  # (kind, key) -> company name counts
for r in rows:
    b = board_of(r[5])
    if b:
        boards[b][r[0]] += 1
# boards seen in the wider lists, closed postings included: they say where a company posts, not what is open now
for p in (simplify_path, newgrad_path):
    for x in load(p):
        b, co = board_of(x.get("url", "")), x.get("company_name", "")
        # Workday boards are slow to read, so only those of companies worth the wait
        if b and co and (b in boards or b[0] != "workday" or companies.rank(co) >= 2):
            boards[b][co] += 1
for kind, names in companies.d["boards"].items():
    for key, co in names.items():
        same = next((b for b in boards if b[0] == kind and b[1].lower() == key), (kind, key))
        boards[same][co] += 1000  # the name in companies.json wins


def iso(s):
    try:
        return date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def greenhouse(key, co):
    d = fetch(f"https://boards-api.greenhouse.io/v1/boards/{key}/jobs")
    if d is None:
        return None
    out = []
    for j in d.get("jobs", []):
        if wanted(j.get("title", ""), TODAY) is not None:
            out.append((co, j["title"], us_locs((j.get("location") or {}).get("name", "")), re.sub("^http:", "https:", j.get("absolute_url", "")), iso(j.get("first_published") or j.get("updated_at")), {}))
    return out


def lever(key, co):
    d = fetch(f"https://api.lever.co/v0/postings/{key}?mode=json")
    if d is None:
        return None
    out = []
    for j in d if isinstance(d, list) else []:
        if wanted(j.get("text", ""), TODAY) is not None:
            c = j.get("categories") or {}
            locs = [u for l in (c.get("allLocations") or [c.get("location", "")]) for u in us_locs(l)]
            mode = {"remote": "r", "hybrid": "h", "onsite": "o"}.get(j.get("workplaceType", ""))
            out.append((co, j["text"], [l for l in locs if l], j.get("hostedUrl", ""), from_ts((j.get("createdAt") or 0) / 1000), {"m": mode} if mode else {}))
    return out


def ashby(key, co):
    d = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{key}")
    if d is None:
        return None
    out = []
    for j in d.get("jobs", []):
        if wanted(j.get("title", ""), TODAY) is not None:
            names = [j.get("location", "")] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
            locs = [u for l in names for u in us_locs(l)]
            if j.get("isRemote") and not any(locs) and re.search(r"united states|usa|\bus\b", json.dumps(j.get("address") or {}), re.I):
                locs = ["Remote in USA"]
            mode = {"Remote": "r", "Hybrid": "h", "OnSite": "o"}.get(j.get("workplaceType", ""))
            out.append((co, j["title"], [l for l in locs if l], j.get("jobUrl", ""), iso(j.get("publishedAt")), {"m": mode} if mode else {}))
    return out


def smart(key, co):
    out = []
    for off in range(0, 1500, 100):
        d = fetch(f"https://api.smartrecruiters.com/v1/companies/{key}/postings?limit=100&offset={off}")
        if d is None:
            return out or None
        for j in d.get("content", []):
            loc = j.get("location") or {}
            if wanted(j.get("name", ""), TODAY) is not None and (loc.get("country") or "").lower() == "us":
                l = "Remote in USA" if loc.get("remote") else us_loc(f"{loc.get('city', '')}, {(loc.get('region') or '').strip()}")
                out.append((co, j["name"], [l] if l else ["United States"], f"https://jobs.smartrecruiters.com/{key}/{j['id']}", iso(j.get("releasedDate")), {}))
        if len(d.get("content", [])) < 100:
            break
    return out


def posted_on(text):
    """Workday's 'Posted Today', 'Posted 3 Days Ago', 'Posted 30+ Days Ago'."""
    t = (text or "").lower()
    n = 0 if "today" in t else 1 if "yesterday" in t else int((re.search(r"(\d+)\+? day", t) or [0, -1])[1])
    return TODAY - timedelta(days=n) if n >= 0 else None


def workday(key, co):
    tenant, wd, site = key
    host = f"https://{tenant}.{wd}.myworkdayjobs.com"
    out = []
    for off in range(0, 100, 20):
        d = fetch(f"{host}/wday/cxs/{tenant}/{site}/jobs", {"appliedFacets": {}, "limit": 20, "offset": off, "searchText": "intern"})
        if d is None:
            return out or None
        posts = d.get("jobPostings") or []
        keep = [p for p in posts if wanted(p.get("title", ""), TODAY) is not None]
        for p in keep:
            if time.time() - START > BUDGET:
                return out
            text = p.get("locationsText") or ""
            quick = us_loc(text)
            if quick or NOT_US.search(text):  # the listing already says where; no need to open the posting
                if quick:
                    out.append((co, p["title"], [quick], f"{host}/{site}{p['externalPath']}", posted_on(p.get("postedOn")), {}))
                continue
            info = ((fetch(f"{host}/wday/cxs/{tenant}/{site}{p['externalPath']}") or {}).get("jobPostingInfo") or {})
            if not info:
                continue
            names = [info.get("location", "")] + (info.get("additionalLocations") or [])
            locs = [us_loc(l) for l in names]
            country = ((info.get("country") or {}).get("descriptor") or "")
            if not any(locs) and country == "United States of America":
                locs = ["United States"]
            if not any(locs) or (country and country != "United States of America" and not any(locs[1:])):
                continue
            out.append((co, p["title"], [l for l in locs if l], f"{host}/{site}{p['externalPath']}", iso(info.get("startDate")) or posted_on(p.get("postedOn")), {}))
        if not keep or len(posts) < 20:
            break
    return out


KIND = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smart": smart, "workday": workday}
name_of = lambda b: "/".join((b[0],) + (b[1] if isinstance(b[1], tuple) else (b[1],)))
try:
    last_read = json.load(open(report_path)).get("last_read", {})
except Exception:
    last_read = {}
read = {}  # board -> its roles, for the boards that answered


def crawl(b):
    if time.time() - START > BUDGET:
        return
    try:
        found = KIND[b[0]](b[1], boards[b].most_common(1)[0][0])
    except Exception:
        found = None
    if found is not None:
        read[b] = found


def turn(b):
    """Top companies first, then the boards that have waited longest."""
    return -companies.rank(boards[b].most_common(1)[0][0]), last_read.get(name_of(b), ""), -sum(boards[b].values()), str(b)


with ThreadPoolExecutor(16) as quick, ThreadPoolExecutor(6) as slow:
    for b in sorted(boards, key=turn):
        (slow if b[0] == "workday" else quick).submit(crawl, b)
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
for b in sorted(read, key=turn):
    last_read[name_of(b)] = now
    for co, title, locs, url, posted, extra in read[b]:
        # Palantir or Neuralink keep the same undated posting up for years; from an unknown company it is usually forgotten
        if "2027" not in title and posted and TODAY - posted > timedelta(days=365) and companies.rank(co) < 2:
            continue
        job = wanted(title, TODAY) or {}
        if posted and TODAY - posted > timedelta(days=180) and (job.get("k") == "n" or "ns" in job and terms_in(title, TODAY)):
            continue
        add(co, title, locs, cat_of(title), grad_flag(title), url, posted,
            {**extra, **job, "bd": TODAY.isoformat()}, source="employer job boards")

# roles found on an earlier run, on boards this run did not get to
try:
    old = json.load(open(previous_path, encoding="utf-8"))
    since = max(0, (TODAY - date.fromisoformat(old["updated"])).days)
except Exception:
    old, since = {"rows": []}, 0
for r in old["rows"]:
    seen, b = (r[8] or {}).get("bd"), board_of(r[5])
    if seen and b not in read and TODAY - date.fromisoformat(seen) <= timedelta(days=KEEP_DAYS):
        m, k = re.fullmatch(r"(\d+)d", r[7] or ""), kinds(r[1]) or "i"
        add(r[0], r[1], r[2], r[3], r[4], r[5], TODAY - timedelta(days=int(m[1]) + since) if m else r[7], r[8] if "k" in r[8] or k == "i" else {**r[8], "k": k}, source="kept from an earlier run")

data["source"] = "SimplifyJobs, vanshb03, coawp.com (CC BY 4.0) and employers' own job boards"
json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
done = Counter(b[0] for b in read)
summary = {"added": dict(added), "boards": {k: f"{done[k]} of {sum(1 for b in boards if b[0] == k)}" for k in KIND}, "seconds": round(time.time() - START),
           "last_read": {k: v for k, v in sorted(last_read.items()) if k.startswith("workday/")}}
print(f"added {sum(added.values())} roles ({', '.join(f'{v} from {k}' for k, v in added.items())}); "
      f"read {len(read)} of {len(boards)} job boards; {len(rows)} in all")
if report_path:
    json.dump(summary, open(report_path, "w"), indent=1)
