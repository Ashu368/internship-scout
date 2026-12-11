"""Add more Summer 2027 internships to internships.json from three more places.

Usage: python3 -I add_sources.py internships.json simplify_listings.json vansh_listings.json [report.json]

1. SimplifyJobs' full data file. The README that build_data.py reads shows only part of it.
   https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json
2. vanshb03/Summer2027-Internships, another student run list. Its links go through a short link
   service, so each one is followed to the company's own posting first; links that do not lead
   to a company page are skipped.
   https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/dev/.github/scripts/listings.json
3. Employers' own job boards. For every Greenhouse, Lever, Ashby, Workday and SmartRecruiters board
   already in the list, read the board's public job listing (the same one the company's careers page
   uses) and add every Summer 2027 intern or co-op posting the lists missed. This is what fills in
   roles for majors the student lists cover thinly, since those boards post every kind of intern.

Every added row links straight to the employer's posting. check_open.py runs after this and drops
closed ones and reads each posting for citizenship, sponsorship and graduation year.
Either input file may be missing or empty; that source is then skipped.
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
from datetime import date, datetime, timezone
from urllib.parse import urlparse

path, simplify_path, vansh_path = sys.argv[1], sys.argv[2], sys.argv[3]
report_path = sys.argv[4] if len(sys.argv) > 4 else None
data = json.load(open(path, encoding="utf-8"))
rows = data["rows"]
TODAY = date.today()
START = time.time()
BUDGET = 1200  # seconds for the job board crawl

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
                return json.loads(r.read(6_000_000).decode("utf-8", "replace"))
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
                url = urllib.parse.urljoin(url, loc)
                continue
            return url if e.code in (403, 405) else None
        except Exception:
            return None
    return url


# ---------- shared helpers ----------
def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def title_key(company, title):
    words = set(norm(title).split()) - {"intern", "internship", "summer", "2027", "co", "op", "student", "engineering", "engineer"}
    return norm(company), frozenset(words)


def url_key(u):
    p = urlparse(u)
    return p.netloc.lower() + p.path.rstrip("/").lower()


def age(d):
    if not d:
        return ""
    days = max(0, (TODAY - d).days)
    return f"{days}d" if days < 30 else f"{days // 30}mo"


STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR".split())
STATE_NAMES = {"alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
               "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY",
               "louisiana": "LA", "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO",
               "montana": "MT", "nebraska": "NE", "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
               "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI",
               "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT", "virginia": "VA", "washington": "WA",
               "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY", "district of columbia": "DC", "puerto rico": "PR"}
NOT_US = re.compile(r"canada|ontario|toronto|vancouver, bc|british columbia|quebec|montreal|alberta|calgary|\buk\b|united kingdom|england|london|ireland|dublin|"
                    r"india|bengaluru|bangalore|hyderabad|pune|germany|france|paris|netherlands|amsterdam|japan|tokyo|singapore|australia|sydney|china|shanghai|"
                    r"beijing|mexico|israel|poland|spain|switzerland|zurich|sweden|brazil|korea|taiwan|hong kong|colombia|costa rica|philippines|malaysia|"
                    r"vietnam|argentina|chile|italy|belgium|austria|denmark|norway|finland|czech|hungary|romania|portugal|emea|apac|latam", re.I)


def us_loc(text):
    """'Atlanta, GA' style string for a US place, 'Remote in USA', or None when not clearly in the US."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    t = re.sub(r"^(hybrid|on-?site|in office)\s*[-:–]\s*|\s*\((hybrid|on-?site|in office)\)$", "", t, flags=re.I)  # "Hybrid - San Mateo, CA"
    if not t or NOT_US.search(t):
        return None
    if re.search(r"remote", t, re.I):
        return "Remote in USA" if re.search(r"us|united states|america", t, re.I) or not re.search(r"[A-Za-z]{4,}\s*-\s*", t) else None
    m = re.match(r"^(?:US|USA|United States)[\s,-]+([A-Z]{2})[\s,-]+(.+)$", t)  # US-GA-Atlanta
    if m and m.group(1) in STATES:
        return f"{m.group(2).strip().title()}, {m.group(1)}"
    m = re.match(r"^(?:USA|US|United States(?: of America)?)\s*[-,]\s*([A-Za-z .]+?)\s*[-,]\s*(.+)$", t)  # USA - Georgia - Atlanta
    if m and m.group(1).strip().lower() in STATE_NAMES:
        return f"{m.group(2).strip()}, {STATE_NAMES[m.group(1).strip().lower()]}"
    m = re.match(r"^(.+?),\s*([A-Z]{2})(?:,?\s*(?:US|USA|United States)?)?(?:\s+\d{5})?$", t)  # Atlanta, GA
    if m and m.group(2) in STATES:
        return f"{m.group(1).strip()}, {m.group(2)}"
    m = re.match(r"^(.+?),\s*([A-Za-z ]+?)(?:,\s*(?:US|USA|United States(?: of America)?))?$", t)  # Atlanta, Georgia
    if m and m.group(2).strip().lower() in STATE_NAMES:
        return f"{m.group(1).strip()}, {STATE_NAMES[m.group(2).strip().lower()]}"
    if t.lower() in STATE_NAMES:
        return t.title()
    if re.fullmatch(r"(US|USA|United States(?: of America)?)", t, re.I):
        return "United States"
    return None


INTERN = re.compile(r"\b(interns?|internships?|co-?ops?|summer (analyst|associate|scholar|fellow)s?|summer program)\b", re.I)
WRONG_TERM = re.compile(r"\b(spring|fall|autumn|winter)\b|\b20(2[0-6]|2[89])\b|\bnew grad|full[- ]time|\bpart[- ]time\b|year[- ]round", re.I)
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
seen_title = {title_key(r[0], r[1]) for r in rows}
added = Counter()
mine = {}


def add(company, title, locs, cat, flags, url, posted=None, extra=None, source=""):
    locs = [l for l in dict.fromkeys(locs) if l]
    if not company or not title or not url.startswith("https://") or not locs:
        return
    tk = title_key(company, title)
    if tk in mine:  # same internship posted in another city: add the city
        mine[tk][2] += [l for l in locs if l not in mine[tk][2]]
        return
    if url_key(url) in seen_url or tk in seen_title:
        return
    ex = dict(extra or {})
    if any(re.search(r"remote", l, re.I) for l in locs):
        ex["m"] = "r"
    row = [company, title, locs, cat, flags, url, urlparse(url).netloc.lower(), age(posted), ex or None]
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
    if not x.get("active") or not x.get("is_visible", True) or "Summer 2027" not in (x.get("terms") or []):
        continue
    locs = [us_loc(l) or (l if re.fullmatch(r"remote in usa|remote", l.strip(), re.I) else None) for l in x.get("locations") or []]
    locs = [("Remote in USA" if l and l.lower() == "remote" else l) for l in locs if l]
    if not locs:
        continue
    add(x.get("company_name", ""), x.get("title", ""), locs, SIMPLIFY_CAT.get(x.get("category")) or cat_of(x.get("title", "")),
        list_flags(x), x.get("url", ""), from_ts(x.get("date_posted")), source="SimplifyJobs data file")

# ---------- 2. vanshb03 list, links followed to the company page ----------
todo = []
for x in load(vansh_path):
    if not x.get("active") or not x.get("is_visible", True) or x.get("season") != "Summer":
        continue
    locs = [("Remote in USA" if l.strip().lower() == "remote" else us_loc(l)) for l in x.get("locations") or []]
    locs = [l for l in locs if l]
    if not locs or title_key(x.get("company_name", ""), x.get("title", "")) in seen_title:
        continue
    todo.append((x, locs))
with ThreadPoolExecutor(12) as ex:
    real = list(ex.map(lambda t: resolve(t[0].get("url", "")), todo))
for (x, locs), url in zip(todo, real):
    if url and url.startswith("https://") and "vansh" not in urlparse(url).netloc:
        add(x.get("company_name", ""), x.get("title", ""), locs, cat_of(x.get("title", "")), list_flags(x), url,
            from_ts(x.get("date_posted")), source="vanshb03 list")

# ---------- 3. employers' own job boards ----------
boards = defaultdict(Counter)  # (kind, key) -> company name counts
for r in rows:
    u = r[5]
    m = re.match(r"https://([\w-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)/", u)
    if m:
        boards[("workday", m.groups())][r[0]] += 1
        continue
    m = re.search(r"(?:boards|job-boards)\.greenhouse\.io/(\w+)", u)
    if m:
        boards[("greenhouse", m.group(1))][r[0]] += 1
        continue
    m = re.match(r"https://jobs\.lever\.co/([\w.-]+)/", u)
    if m:
        boards[("lever", m.group(1))][r[0]] += 1
        continue
    m = re.match(r"https://jobs\.ashbyhq\.com/([\w.%-]+)/", u)
    if m:
        boards[("ashby", m.group(1))][r[0]] += 1
        continue
    m = re.match(r"https://jobs\.smartrecruiters\.com/([\w-]+)/", u)
    if m:
        boards[("smart", m.group(1))][r[0]] += 1


def wants(title):
    return bool(INTERN.search(title)) and not WRONG_TERM.search(title)


def iso(s):
    try:
        return date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def greenhouse(key, co):
    d = fetch(f"https://boards-api.greenhouse.io/v1/boards/{key}/jobs") or {}
    out = []
    for j in d.get("jobs", []):
        if wants(j.get("title", "")):
            locs = [us_loc(l) for l in re.split(r";|\||/| or ", (j.get("location") or {}).get("name", ""))]
            out.append((co, j["title"], [l for l in locs if l], j.get("absolute_url", ""), iso(j.get("first_published") or j.get("updated_at")), {}))
    return out


def lever(key, co):
    d = fetch(f"https://api.lever.co/v0/postings/{key}?mode=json") or []
    out = []
    for j in d if isinstance(d, list) else []:
        if wants(j.get("text", "")):
            c = j.get("categories") or {}
            locs = [us_loc(l) for l in (c.get("allLocations") or [c.get("location", "")])]
            mode = {"remote": "r", "hybrid": "h", "onsite": "o"}.get(j.get("workplaceType", ""))
            out.append((co, j["text"], [l for l in locs if l], j.get("hostedUrl", ""), from_ts((j.get("createdAt") or 0) / 1000), {"m": mode} if mode else {}))
    return out


def ashby(key, co):
    d = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{key}") or {}
    out = []
    for j in d.get("jobs", []):
        if wants(j.get("title", "")):
            names = [j.get("location", "")] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
            locs = [us_loc(l) for l in names]
            if j.get("isRemote") and not any(locs) and re.search(r"united states|usa|\bus\b", json.dumps(j.get("address") or {}), re.I):
                locs = ["Remote in USA"]
            mode = {"Remote": "r", "Hybrid": "h", "OnSite": "o"}.get(j.get("workplaceType", ""))
            out.append((co, j["title"], [l for l in locs if l], j.get("jobUrl", ""), iso(j.get("publishedAt")), {"m": mode} if mode else {}))
    return out


def smart(key, co):
    out = []
    for off in range(0, 1500, 100):
        d = fetch(f"https://api.smartrecruiters.com/v1/companies/{key}/postings?limit=100&offset={off}") or {}
        for j in d.get("content", []):
            loc = j.get("location") or {}
            if wants(j.get("name", "")) and (loc.get("country") or "").lower() == "us":
                l = "Remote in USA" if loc.get("remote") else us_loc(f"{loc.get('city', '')}, {(loc.get('region') or '').strip()}")
                out.append((co, j["name"], [l] if l else ["United States"], f"https://jobs.smartrecruiters.com/{key}/{j['id']}", iso(j.get("releasedDate")), {}))
        if len(d.get("content", [])) < 100:
            break
    return out


def workday(key, co):
    tenant, wd, site = key
    host = f"https://{tenant}.{wd}.myworkdayjobs.com"
    out = []
    for off in range(0, 100, 20):
        d = fetch(f"{host}/wday/cxs/{tenant}/{site}/jobs", {"appliedFacets": {}, "limit": 20, "offset": off, "searchText": "intern"})
        posts = (d or {}).get("jobPostings") or []
        keep = [p for p in posts if wants(p.get("title", ""))]
        for p in keep:
            if time.time() - START > BUDGET:
                return out
            text = p.get("locationsText") or ""
            quick = us_loc(text)
            if quick or NOT_US.search(text):  # the listing already says where; no need to open the posting
                if quick:
                    out.append((co, p["title"], [quick], f"{host}/{site}{p['externalPath']}", None, {}))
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
            out.append((co, p["title"], [l for l in locs if l], f"{host}/{site}{p['externalPath']}", iso(info.get("startDate")), {}))
        if not keep or len(posts) < 20:
            break
    return out


KIND = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smart": smart, "workday": workday}
done = Counter()


def crawl(item):
    (kind, key), names = item
    if time.time() - START > BUDGET:
        return []
    try:
        res = KIND[kind](key, names.most_common(1)[0][0])
        done[kind] += 1
        return res
    except Exception:
        return []


with ThreadPoolExecutor(10) as ex:
    found = list(ex.map(crawl, sorted(boards.items(), key=lambda b: (b[0][0] == "workday", -sum(b[1].values())))))
for res in found:
    for co, title, locs, url, posted, extra in res:
        add(co, title, locs, cat_of(title), grad_flag(title), url, posted, extra, source="employer job boards")

data["source"] = "SimplifyJobs, vanshb03, coawp.com (CC BY 4.0) and employers' own job boards"
json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
summary = {"added": dict(added), "boards": {k: f"{done[k]} of {sum(1 for b in boards if b[0] == k)}" for k in KIND}, "seconds": round(time.time() - START)}
print(f"added {sum(added.values())} roles ({', '.join(f'{v} from {k}' for k, v in added.items())}); "
      f"read {sum(done.values())} of {len(boards)} job boards; {len(rows)} in all")
if report_path:
    json.dump(summary, open(report_path, "w"), indent=1)
