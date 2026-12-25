"""What kind of job a posting is and which term it is for, going by its title.

Kinds (r[8].k, letters, more than one is possible; left out when it is just "i"):
  i internship, c co-op, f fellowship or residency, n full time job for new graduates, p part time or student job, a apprenticeship
Terms (r[8].t): "Winter 2027", "Spring 2027", "Summer 2027", "Fall 2027" and so on. ns = 1 when nothing says which.
A role with neither t nor ns is for the main term, Summer 2027.
"""
import re
from datetime import date

MAIN = "Summer 2027"
SEASONS = ["Winter", "Spring", "Summer", "Fall"]
LAST_DAY = {"Winter": (2, 15), "Spring": (3, 31), "Summer": (7, 31), "Fall": (10, 15)}  # after this it is too late to start

INTERN = re.compile(r"\b(interns?|internships?|externs?|externships?|summer (analyst|associate|scholar|student)s?|summer program)\b", re.I)
COOP = re.compile(r"\bco-?ops?\b", re.I)
FELLOW = re.compile(r"\bfellowships?\b|\b(summer|student|undergrad\w*|graduate|campus|policy|engineering|product|venture|founder'?s?|impact|20\d\d)\b.{0,30}\bfellows?\b|\bfellows? (program|20\d\d)|\bfellows?,? intern|"
                    r"\bai ?(/ ?ml|ml)?\b.{0,20}\bresiden(t|cy)\b|\b(engineering|research|software|product|design|technology) residency\b", re.I)
NOT_FELLOW = re.compile(r"\bsenior\b|\bsr\b|distinguished|principal|post-?doc|physician|surg|faculty|staff|\bmanager\b|director|coordinator|veterinar|dental|\bpgy|nurs|medical|cardio|oncology fellow|clinical fellow|attending", re.I)
NEW_GRAD = re.compile(r"\bnew (college |university )?grad(uate)?s?\b|\brecent (college )?grad(uate)?s?\b|\b(university|college|campus) (grad(uate)?s?|hire)\b|\bearly[- ]career\b|\bentry[- ]level\b|\bclass of 202[67]\b|"
                      r"\brotational\b.{0,25}\bprogram\b|\bleadership development program\b|\bgraduate (development|rotation\w*|engineer|analyst|training) ?program\b|\b202[67]\b.{0,40}\bfull[- ]time\b|\bfull[- ]time\b.{0,40}\b202[67]\b", re.I)
NOT_NEW = re.compile(r"\bsenior\b|\bsr\b|\bstaff\b|principal|\bmanager\b|director|\bhead of\b|\blead\b|recruit|coordinator|talent|\b(ii|iii|iv)\b|\bpart[- ]time\b|\bphysician|\bnurs|technician|\btherapist|behavior|\bdriver|warehouse|cashier|caregiver|barista|\bstore\b|seasonal", re.I)
PART = re.compile(r"\bpart[- ]time\b", re.I)
STUDENT = re.compile(r"\b(student|working student|campus ambassador|student (worker|assistant|job)|undergraduate (research )?assistant)\b", re.I)
APPRENTICE = re.compile(r"\bapprentice(ship)?s?\b", re.I)
NOT_INTERN = re.compile(r"\bintern(ship)?s? (program )?(manager|coordinator|recruiter|supervisor|lead)\b|\b(manager|recruiter|coordinator),? .*\bintern(ship)?s?\b program", re.I)
# Not an opening a student can apply to: talent pools, and SkillBridge, which is only for people leaving the military.
NO_OPENING = re.compile(r"\bskill ?bridge\b|\bgeneral (interest|application|(internship|intern) application)\b|\bexpressions? of interest\b|\b(internship|intern) inquir(y|ies)\b|\btalent (pool|community|network|pipeline)\b", re.I)

SEASON = re.compile(r"\b(winter|spring|summer|fall|autumn)\b(?! (training|protection|arrest|sports?|classic|creek|valley|hill|street|road|branch|river|risk|detection|prevention))", re.I)
YEAR = re.compile(r"(?<!\d)(?:20|')(2\d)(?!\d)")
MON = r"(jan|feb|mar|apr|may|june?|july?|aug|sept?|oct)(?:uary|ruary|ch|il|ust|ember|tember|ober)?\.?"
START = re.compile(rf"\b{MON}(?:\s*(?:-|–|to)\s*(?:[a-z]{{3,9}})\.?)?,? ?(?:20|')(2\d)\b", re.I)  # the first month of "May - Aug 2027"
MONTH = {"jan": "Winter", "feb": "Winter", "mar": "Spring", "apr": "Spring", "may": "Summer", "jun": "Summer", "jul": "Summer", "aug": "Fall", "sep": "Fall", "oct": "Fall"}


def upcoming(term, today):
    season, year = term.split()
    return date(int(year), *LAST_DAY[season]) >= today and int(year) <= today.year + 2  # nobody hires for 2030 yet; that is a typing slip


def in_order(terms):
    return sorted(dict.fromkeys(terms), key=lambda t: (int(t.split()[1]), SEASONS.index(t.split()[0])))


def terms_in(title, today):
    """The terms a title names. A season with no year is the next one: "Fall Intern" seen in December is next fall."""
    years = [(m.start(), 2000 + int(m[1])) for m in YEAR.finditer(title)]
    out = []
    for m in SEASON.finditer(title):
        s = "Fall" if m[1].lower() == "autumn" else m[1].capitalize()
        after, before = [y for at, y in years if at > m.start()], [y for at, y in years if at < m.start()]
        if after or before:
            y = after[0] if after else before[-1]
            if s == "Winter" and re.match(r"\s*20\d\d\s*[-/–]\s*(20)?\d\d\b", title[m.end():]):
                y += 1  # Winter 2026/27 is the one that ends in 2027
        else:
            y = today.year if upcoming(f"{s} {today.year}", today) else today.year + 1
        out.append(f"{s} {y}")
    if not out:
        out = [f"{MONTH[m[1][:3].lower()]} 20{m[2]}" for m in START.finditer(title)]
    return in_order(out)


def kind_in_list(title):
    """The same for a posting from a list of internships, where the title need not say so."""
    if NO_OPENING.search(title):
        return ""
    k = kinds(title)
    return k if k and k != "n" else "f" if re.search(r"\bfellow|\bresiden(t|cy)\b", title, re.I) else "p" if PART.search(title) else "i"


def kinds(title):
    """Letters for what the title says it is, '' when it is none of the kinds in the list."""
    if NOT_INTERN.search(title) or NO_OPENING.search(title):
        return ""
    k = ("i" if INTERN.search(title) else "") + ("c" if COOP.search(title) else "")
    if FELLOW.search(title) and not NOT_FELLOW.search(title):
        k += "f"
    if not k and NEW_GRAD.search(title) and not NOT_NEW.search(title):
        return "n"
    if APPRENTICE.search(title) and not NOT_NEW.search(title):
        k += "a"
    if PART.search(title) and (k or STUDENT.search(title)):
        k += "p"
    return k


def wanted(title, today, terms=None, kind=None):
    """What to keep about a posting: {k, t, ns} (each only when needed), or None when it is not for this list.

    terms: the terms the source gives, if it does. kind: what the source says it is, if the title does not have to."""
    k = kind if kind is not None else kinds(title)
    if not k or NO_OPENING.search(title):
        return None
    out = {} if k == "i" else {"k": k}
    if k == "n":  # full time jobs have a start date, not a term
        return out
    named = in_order(terms or []) or terms_in(title, today)
    if named:
        open_ones = [t for t in named if upcoming(t, today)]
        if not open_ones:
            return None
        return out if open_ones == [MAIN] else {**out, "t": open_ones}
    years = [2000 + int(m[1]) for m in YEAR.finditer(title)]
    if years and max(years) < int(MAIN[-4:]):
        return None
    if years and min(years) > int(MAIN[-4:]):
        return {**out, "t": [f"Summer {min(years)}"]}
    return out if years else {**out, "ns": 1}


def slot(extra):
    """Two postings with the same title are still two openings when one is full time or for another term."""
    e = extra or {}
    return "n" in e.get("k", ""), "" if MAIN in e.get("t", [MAIN]) else e["t"][0]


# ---------- terms in the text of a posting ----------
SAID = re.compile(r"\b(winter|spring|summer|fall|autumn)(?: (?:of|term|semester))?,? (20\d\d)\b|\b(20\d\d) (winter|spring|summer|fall|autumn)\b", re.I)
ABOUT_JOB = re.compile(r"intern|co-?op|program|\bterm\b|semester|session|start|begin|position|role|join|opportunit|cohort|fellow", re.I)
NOT_JOB = re.compile(r"graduat|degree|diploma|class of|full[- ]time|return(ing)? (to|for|offer)|convert|completed|enrolled|semester following|after", re.I)


def terms_said(text, today):
    """The terms a posting's text gives for the job itself, not for graduating or for a job after it."""
    found = []
    for m in SAID.finditer(text):
        s, y = (m[1], m[2]) if m[1] else (m[4], m[3])
        before, after = text[max(0, m.start() - 60):m.start()], text[m.end():m.end() + 45]
        if NOT_JOB.search(before) or re.search(r"^[^.;]{0,25}graduat", after, re.I) or not ABOUT_JOB.search(before[-45:] + after):
            continue
        found.append(f"{'Fall' if s.lower() == 'autumn' else s.capitalize()} {y}")
    return [t for t in in_order(found) if upcoming(t, today)]
