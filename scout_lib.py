"""Shared helpers for the Internship Scout data scripts: places, titles, links and companies.

The scripts run with `python3 -I`, which leaves their own folder off the import path, so each one adds it:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
"""
import json
import os
import re
from datetime import date
from urllib.parse import parse_qsl, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


# ---------- titles ----------
TITLE_STOP = {"intern", "interns", "internship", "internships", "summer", "2027", "co", "op", "ops", "coop", "student", "the", "and", "of"}


def title_words(title):
    """The words that tell two roles apart. Engineer and engineering count as the same word."""
    return frozenset("engineer" if w == "engineering" else w for w in norm(title).split() if w not in TITLE_STOP)


INTERN = re.compile(r"\b(interns?|internships?|co-?ops?|summer (analyst|associate|scholar|fellow)s?|summer program)\b", re.I)
NOT_INTERN = re.compile(r"\bintern(ship)?s? (program )?(manager|coordinator|recruiter|supervisor|lead)\b|\b(manager|recruiter|coordinator),? .*\bintern(ship)?s?\b program", re.I)
WRONG_TERM = re.compile(r"\b(spring|fall|autumn|winter)\b|\b20(2[0-6]|2[89])\b|\bnew grad|full[- ]time|\bpart[- ]time\b|year[- ]round", re.I)
RIGHT_TERM = re.compile(r"summer[^a-z0-9]{0,3}(of )?(20|')?27\b|\b2027[^a-z0-9]{0,3}summer|\b(spring|fall|winter)\s*(/|&|and|or|,|-)\s*summer\b(?!.*\b202[0-6]\b)|\bsummer\s*(/|&|and|or|,|-)\s*fall\b(?!.*\b202[0-6]\b)", re.I)

# Not an opening a student can apply to: talent pools, and SkillBridge, which is only for people leaving the military.
NO_OPENING = re.compile(r"\bskill ?bridge\b|\bgeneral (interest|application|(internship|intern) application)\b|\bexpressions? of interest\b|\b(internship|intern) inquir(y|ies)\b|\btalent (pool|community|network|pipeline)\b", re.I)
OTHER_START = re.compile(r"\b(jan(uary)?|sept?(ember)?|oct(ober)?|nov(ember)?)\.? ?(20|')2\d,? start\b", re.I)


def wants(title):
    """Is this a Summer 2027 internship, going by its title?"""
    if not INTERN.search(title) or NOT_INTERN.search(title) or NO_OPENING.search(title) or OTHER_START.search(title):
        return False
    return bool(RIGHT_TERM.search(title)) or not WRONG_TERM.search(title)


# ---------- role types ----------
# The lists sort many roles by hand or by guess ("Business Administration" under data, "Safety" under finance).
# When the title plainly names a type, the title wins. First match first.
PLAIN = [(c, re.compile(p, re.I)) for c, p in [
    ("law", r"\blegal\b|\blaw (clerk|school|student|firm|/)|\blaw,|\blaw intern|^law\b|paralegal|attorney|litigation|\b[12]l\b|general counsel|legal counsel"),
    ("hr", r"human resou?r?ces?\b|\bhr\b|talent (acquisition|management|development)|\brecruit(ing|ment|er)\b(?! (kit|system|program))|people (operations|team|partner)|payroll(?! tax)|\bcompensation\b|employee (relations|experience)|learning (&|and) (organizational )?development"),
    ("quant", r"quantitative (trad|research|dev|strat|analy|financ)|\bquant\b|\btrader\b|algorithmic trading"),
    ("it", r"cyber|information (security|technology|systems)|help ?desk|network (engineer|admin|security)|infosec|(application|cloud|product|it) security|security (engineer|analyst|operations center)"),
    ("fin", r"\baccounting\b|\baccountant|\baudit(ing|or)?\b|\btax\b|\bfinance\b|financial (analy|plan|report|model)|\btreasury\b|\bactuar|underwrit|investment bank|fp&a|wealth management|private equity"),
    ("mkt", r"\bmarketing\b|social media|public relations|copywrit|content (creat|market|strateg)|journalis|\badvertising\b|corporate communications|communications intern|brand (strateg|manage|market)"),
    ("sales", r"\bsales\b(?! (and|&) trading)|business development|account (executive|manage)|customer success"),
    ("pm", r"product (manager|management|owner|design)\b|\bux\b|user (experience|research)|graphic design|(program|project) manage"),
    ("biz", r"supply chain|procurement|logistics|business (administration|operations|analyst|strategy)|\bconsult(ing|ant)\b|\bpurchasing\b|strategic sourcing|operations management"),
    ("hw", r"\bfpga|\basic\b|firmware|embedded|semiconductor|\bpcb\b|\banalog\b|hardware engineer|silicon|design verification"),
    ("swe", r"software (engineer|develop)|web develop|full[- ]?stack|back[- ]?end (engineer|develop|software)|front[- ]?end|mobile develop|\bios\b|\bandroid\b|devops|\bswe\b|site reliability"),
    ("data", r"\bdata (scien|analy|engineer)|machine learning|\bml\b|\bai\b|artificial intelligence|\banalytics\b|business intelligence|computer vision|deep learning"),
    ("eng", r"(mechanical|civil|structural|chemical|electrical|industrial|manufacturing|quality|aerospace|environmental|process|materials|nuclear|petroleum|geotechnical|transportation|construction|field|project|hvac|systems|test|biomedical) engineer|\bconstruction\b|\behs\b|\beh&s\b|health (&|and) safety|(safety|surveying|land survey),? intern|^safety\b"),
    ("sci", r"\bnurs(e|ing)\b|clinical|biolog|chemist|\bpharmac|laborator|patient|epidemi|(drug|patient|local) safety|\btherap|genomic|toxicolog|neurosci|oncolog"),
]]
IT_ALONE = re.compile(r"\bIT\b")  # capitals only: "it" is also a word
# Types that share titles, so the list's own choice stands: "AI Engineer" is both software and AI
ALIKE = {("swe", "data"), ("data", "swe"), ("sci", "data"), ("data", "sci"), ("fin", "quant"), ("quant", "fin"), ("eng", "pm"), ("hw", "eng"), ("eng", "hw"),
         ("biz", "pm"), ("quant", "data"), ("quant", "swe"), ("hw", "data"), ("it", "swe"), ("biz", "data"), ("mkt", "data"), ("swe", "hr")}


def settle_cat(title, cat):
    """The role type for this title: the one the list gave, unless the title plainly says another."""
    says = [c for c, p in PLAIN if p.search(title)]
    if IT_ALONE.search(title) and "it" not in says:
        says.append("it")
    if not says or cat in says or (cat, says[0]) in ALIKE:
        return cat
    return says[0]


# ---------- links ----------
# Some sites keep the job number after the "?" (stripe.com/jobs/search?gh_jid=123), so it has to count as part of the link.
TRACKING = re.compile(r"^(utm_.*|ref|referrer|source|src|embed|mobile|needsredirect|lang|locale|in_iframe|iis|iisn|ats|cid|codes|gh_src|lever-.*|domain|hl|from|trk|nl|fr|jun1offset|jan1offset|width|height|bga)$", re.I)


def url_key(u):
    """Same posting, same key: ignores tracking words, /apply endings and letter case."""
    p = urlparse(u)
    host = re.sub(r"^www\.", "", p.netloc.lower())
    path = re.sub(r"/(apply|application|applymanually|login)$", "", p.path.rstrip("/").lower())
    m = re.search(r"greenhouse\.io$", host) and re.match(r"/([^/]+)/jobs/(\d+)", path)
    if m:
        return "gh:" + m[2]
    q = sorted((k.lower(), v.lower()) for k, v in parse_qsl(p.query) if not TRACKING.match(k))
    gh = next((v for k, v in q if k in ("gh_jid", "token") and v.isdigit()), None)
    if gh:
        return "gh:" + gh
    return host + path + ("?" + "&".join(f"{k}={v}" for k, v in q) if q else "")


# ---------- places ----------
STATE_NAMES = {"alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
               "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY",
               "louisiana": "LA", "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO",
               "montana": "MT", "nebraska": "NE", "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
               "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI",
               "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT", "virginia": "VA", "washington": "WA",
               "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY", "district of columbia": "DC", "puerto rico": "PR"}
STATES = set(STATE_NAMES.values())
# Whole words only: "india" must not match Indiana, nor "mexico" New Mexico.
NOT_US = re.compile(r"\b(canada|ontario|toronto|vancouver, bc|british columbia|qu[eé]bec|montr[eé]al|alberta|calgary|ottawa|uk|united kingdom|england|scotland|wales|london|ireland|dublin|"
                    r"india|bengaluru|bangalore|hyderabad|pune|mumbai|delhi|chennai|gurgaon|gurugram|noida|germany|berlin|munich|france|paris|netherlands|amsterdam|japan|tokyo|singapore|"
                    r"australia|sydney|melbourne, (vic|au)\w*|china|shanghai|beijing|shenzhen|(?<!new )mexico|israel|tel aviv|poland|warsaw|spain|madrid|barcelona|switzerland|z[uü]rich|sweden|stockholm|"
                    r"brazil|s[aã]o paulo|korea|seoul|taiwan|taipei|hong kong|colombia|bogot[aá]|costa rica|philippines|manila|malaysia|vietnam|argentina|chile|italy|milan|belgium|austria|vienna|"
                    r"denmark|copenhagen|norway|finland|czech\w*|prague|hungary|budapest|romania|bucharest|portugal|lisbon|turkey|istanbul|dubai|uae|united arab emirates|saudi arabia|armenia|serbia|"
                    r"greece|egypt|nigeria|kenya|south africa|new zealand|europe|emea|apac|latam)\b", re.I)
# Two letter codes that are a US state and also a country: "Bangalore, IN", "Berlin, DE", "Toronto, CA"
FOREIGN_CITY = {
    "IN": {"bangalore", "bengaluru", "hyderabad", "pune", "mumbai", "chennai", "delhi", "new delhi", "gurgaon", "gurugram", "noida", "kolkata", "ahmedabad"},
    "DE": {"berlin", "munich", "münchen", "hamburg", "frankfurt", "stuttgart", "cologne", "düsseldorf", "dresden", "leipzig", "karlsruhe", "aachen"},
    "CA": {"toronto", "vancouver", "montreal", "montréal", "ottawa", "calgary", "waterloo", "edmonton", "mississauga", "markham", "kitchener", "winnipeg", "halifax", "quebec"},
    "IL": {"tel aviv", "haifa", "jerusalem", "herzliya", "tel aviv-yafo", "petah tikva", "ramat gan"},
    "CO": {"bogota", "bogotá", "medellin", "medellín"}, "MA": {"casablanca", "rabat"}, "AR": {"buenos aires"}, "ID": {"jakarta"}, "PA": {"panama city"},
}
# Cities people write with no state. Student lists write NYC, SF and LA; startups' own boards write "San Francisco".
CITY = {}
for _st, _names in {
    "NY": "new york, new york city, nyc, manhattan, brooklyn, buffalo", "DC": "washington dc, washington d.c., washington d.c, dc, d.c.",
    "CA": "san francisco, los angeles, palo alto, mountain view, menlo park, sunnyvale, san jose, santa clara, san mateo, redwood city, south san francisco, oakland, berkeley, "
          "san diego, el segundo, hawthorne, culver city, santa monica, irvine, costa mesa, long beach, emeryville, burlingame, foster city, cupertino, fremont, alameda, san carlos, torrance, pasadena, sacramento, playa vista, venice",
    "WA": "seattle, bellevue, kirkland, redmond", "MA": "boston, somerville, waltham, watertown", "IL": "chicago", "TX": "austin, dallas, houston, san antonio, fort worth, plano, starbase",
    "CO": "denver, boulder, broomfield", "GA": "atlanta", "FL": "miami, orlando, tampa, jacksonville, fort lauderdale, cape canaveral", "PA": "philadelphia, pittsburgh",
    "UT": "salt lake city, lehi, provo, draper", "OR": "portland, hillsboro, beaverton", "TN": "nashville, memphis, knoxville, chattanooga", "NC": "raleigh, durham, charlotte",
    "MN": "minneapolis", "MI": "detroit, ann arbor, dearborn", "AZ": "phoenix, tempe, scottsdale, chandler, tucson", "OH": "columbus, cleveland, cincinnati",
    "IN": "indianapolis, south bend, bloomington in", "MO": "st louis, st. louis, kansas city", "MD": "baltimore, bethesda", "VA": "reston, mclean", "NV": "las vegas, reno", "WI": "milwaukee, madison",
    "NJ": "jersey city, hoboken", "RI": "providence", "CT": "stamford, new haven", "NM": "albuquerque", "AL": "huntsville, birmingham", "LA": "new orleans", "HI": "honolulu",
}.items():
    for _n in _names.split(","):
        CITY[_n.strip()] = f"{_n.strip().title()}, {_st}"
CITY.update({"new york": "New York, NY", "new york city": "New York, NY", "nyc": "New York, NY", "manhattan": "New York, NY", "sf": "San Francisco, CA", "la": "Los Angeles, CA",
             "south sf": "South San Francisco, CA", "bay area": "San Francisco, CA", "sf bay area": "San Francisco, CA", "san francisco bay area": "San Francisco, CA", "silicon valley": "San Jose, CA",
             "washington dc": "Washington, DC", "washington d.c.": "Washington, DC", "washington d.c": "Washington, DC", "washington, d.c.": "Washington, DC", "dc": "Washington, DC", "d.c.": "Washington, DC",
             "mclean": "McLean, VA", "bloomington in": "Bloomington, IN"})
_US = r"(?:US|USA|U\.S\.|U\.S\.A\.|United States(?: of America)?)"


def us_loc(text):
    """'Atlanta, GA' style string for a US place, 'Remote in USA', or None when it is not clearly in the US."""
    t = re.sub(r"\s+", " ", (text or "").strip())
    t = re.sub(r"^(hybrid|on-?site|in[- ]office)\s*[-:–,]\s*|\s*[-–,(]\s*(hybrid|on-?site|in[- ]office|hq|headquarters|office)\)?$", "", t, flags=re.I)  # "Hybrid - San Mateo, CA"
    t = re.sub(r"\s+(hq|headquarters|office)$", "", t, flags=re.I).strip()
    if not t:
        return None
    if t.lower() in CITY:
        return CITY[t.lower()]
    if re.search(r"remote", t, re.I):
        if NOT_US.search(t):
            return None
        return "Remote in USA" if re.search(r"\bus\b|\busa\b|u\.s\.|united states|america", t, re.I) or not re.search(r"[A-Za-z]{4,}\s*-\s*", t) else None
    m = re.match(rf"^{_US}[\s,-]+([A-Z]{{2}})[\s,-]+(.+)$", t)  # US-GA-Atlanta
    if m and m[1] in STATES:
        return f"{m[2].strip().title()}, {m[1]}"
    m = re.match(rf"^{_US}\s*[-,]\s*([A-Za-z .]+?)\s*[-,]\s*(.+)$", t)  # USA - Georgia - Atlanta
    if m and m[1].strip().lower() in STATE_NAMES:
        return f"{m[2].strip()}, {STATE_NAMES[m[1].strip().lower()]}"
    m = re.match(rf"^(.+?),\s*([A-Z]{{2}})(?:\s+\d{{5}})?(?:,?\s*{_US})?$", t)  # Atlanta, GA
    if m and m[2] in STATES:
        city = m[1].strip()
        return None if city.lower() in FOREIGN_CITY.get(m[2], ()) else f"{city}, {m[2]}"
    m = re.match(rf"^(.+?),\s*([A-Za-z ]+?)(?:,\s*{_US})?$", t)  # Atlanta, Georgia
    if m and m[2].strip().lower() in STATE_NAMES and m[1].strip().lower() != "tbilisi":
        return f"{m[1].strip()}, {STATE_NAMES[m[2].strip().lower()]}"
    if t.lower() in STATE_NAMES:
        return t.title()
    if NOT_US.search(t):
        return None
    m = re.match(rf"^(.+?),\s*{_US}$", t)  # San Francisco, USA
    if m and m[1].strip().lower() in CITY:
        return CITY[m[1].strip().lower()]
    if re.fullmatch(_US + r"|multiple( us)? locations(, " + _US + ")?", t, re.I):
        return "United States"
    return None


def city_list(text):
    """'Alameda, CA, Albuquerque, NM' is two places written as one. Returns them apart, or [] when it is not such a list."""
    bits = [b.strip() for b in (text or "").split(",")]
    out, i = [], 0
    while i + 1 < len(bits):
        st = bits[i + 1] if bits[i + 1] in STATES else STATE_NAMES.get(bits[i + 1].lower())
        if not bits[i] or not st or re.search(r"\d", bits[i]):
            return []
        out.append(tidy_loc(f"{bits[i]}, {st}"))
        i += 2
        if i < len(bits) and re.fullmatch(_US, bits[i]):
            i += 1
    return out if len(out) > 1 and i == len(bits) else []


def us_locs(text):
    """Every US place in a job board's location line, such as 'San Francisco, New York' or 'NYC; Austin, TX'."""
    out = []
    for part in re.split(r";|\||/|•|\bor\b", text or ""):
        bits = [b.strip().lower() for b in part.split(",")]
        if len(bits) > 1 and all(b in CITY for b in bits):
            out += [CITY[b] for b in bits]
        else:
            out += city_list(part) or [us_loc(part)]
    return [l for l in dict.fromkeys(out) if l]


def tidy_loc(l):
    """One spelling per place, so NYC and New York, NY are not two cities. Leaves places abroad as they are."""
    low = l.strip().lower()
    return CITY[low] if low in CITY and low not in STATE_NAMES else l.strip()


# ---------- dates ----------
def age_text(d, today=None):
    if not d:
        return ""
    days = max(0, ((today or date.today()) - d).days)
    return f"{days}d" if days < 30 else f"{days // 30}mo"


# ---------- companies ----------
SUFFIX = re.compile(r"\s+(inc|incorporated|llc|llp|lp|corp|corporation|co|company|ltd|limited|plc|usa)$")


def company_key(name):
    k = norm(re.sub(r"\(.*?\)", " ", name or "").replace("&amp;", "&").replace("'", "").replace("’", ""))
    prev = None
    while prev != k:
        prev, k = k, SUFFIX.sub("", k)
    return re.sub(r"^the ", "", k).replace(" ", "")


class Companies:
    """companies.json: which employers are top (3), well known (2) or startups, and one name for each."""

    def __init__(self, path=os.path.join(HERE, "companies.json")):
        self.d = json.load(open(path, encoding="utf-8"))
        self.by_key = {}
        for group, tier in (("top", 3), ("well_known", 2), ("startups_hot", 0), ("startups", 0)):
            for sector, names in self.d[group].items():
                for entry in names:
                    keys = [company_key(n) for n in entry.split("|")]
                    c = next((self.by_key[k] for k in keys if k in self.by_key), None)
                    if c is None:
                        c = {"name": entry.split("|")[0]}
                        if tier:
                            c["t"] = tier
                    if group.startswith("startups"):
                        c["s"] = sector
                        if group == "startups_hot":
                            c["hot"] = 1
                    for k in keys:
                        self.by_key.setdefault(k, c)

    def get(self, name):
        return self.by_key.get(company_key(name))

    def rank(self, name):
        """3 top or sought after startup, 2 well known or startup, 0 not in the file."""
        c = self.get(name)
        if not c:
            return 0
        return 3 if c.get("t") == 3 or c.get("hot") else 2


# ---------- job boards ----------
def board_of(url):
    """(kind, key) of the public job board a posting is on, or None."""
    m = re.match(r"https://([\w-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)/", url)
    if m:
        return "workday", m.groups()
    m = re.search(r"greenhouse\.io/embed/job_app\?(?:.*&)?for=(\w+)", url) or re.search(r"(?:boards|job-boards)\.greenhouse\.io/(?!embed\b)(\w+)", url)
    if m:
        return "greenhouse", m[1].lower()
    m = re.match(r"https://jobs\.lever\.co/([\w.-]+)", url)
    if m:
        return "lever", m[1]
    m = re.match(r"https://jobs\.ashbyhq\.com/([\w.%-]+)", url)
    if m:
        return "ashby", m[1]
    m = re.match(r"https://jobs\.smartrecruiters\.com/([\w-]+)/", url)
    if m:
        return "smart", m[1]
    return None
