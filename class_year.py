"""Work out which college years a posting is for.

Years are the year a student is in now (the school year before the summer of the internship):
1 freshman, 2 sophomore, 3 junior, 4 senior. A "rising junior" is a sophomore now.
"""
import re

WORD = {"freshman": 1, "freshmen": 1, "frosh": 1, "sophomore": 2, "junior": 3, "senior": 4,
        "first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "penultimate": 3, "final": 4}
NAME = r"(?:fresh(?:man|men)|frosh|sophomore|junior|senior)s?"
NTH = r"(?:first|1st|second|2nd|third|3rd|fourth|4th|penultimate|final)(?:[- ]years?)?"
WHEN = r"(?:rising|entering|upcoming|incoming|current(?:ly)?)"
FILL = r"(?:\s|an?\b|the\b|their\b|your\b|college\b|undergrad(?:uate)?\b|university\b|year\b|" + WHEN + r"\b)*"
JOIN = r"\s*(?:,|/|&|-|–|\bor\b|\band\b|\bto\b|\bthrough\b|\(|\))[\s,/&()]*(?:or\b|and\b)?" + FILL
LIST = re.compile(rf"\b(?:{WHEN}\b{FILL})?(?P<years>{NAME}\b(?:{JOIN}{NAME}\b)*|{NTH}\b(?:{JOIN}{NTH}\b)*)", re.I)
ONE = re.compile(rf"\b(?:{NAME}|{NTH})\b", re.I)
STUDENT = re.compile(r"college|universit|student|undergrad|bachelor|degree|\bmajor|\bgpa\b|school|standing|academic|enrolled|pursuing|studying|of study|class (year|level)|candidate", re.I)
OTHER_JOB = re.compile(r"^\W*(?:-?level\b|team|staff|leader|member|engineer|developer|analyst|associate|manag|colleague|executive|people|employee|professional|stakeholder|"
                       r"consultant|designer|scientist|partner|director|recruit|vice|living|citizen|care\b|hous|of (?:employment|business|operation))", re.I)
ADVANCED = re.compile(r"\blaw\b|\bj\.?d\.?\b|\b[123]l\b|ph\.?\s?d|doctora|master|\bmba\b|medical|pharmd|residen", re.I)
NOT_OPEN = re.compile(r"(?:unable to|cannot|can't|not|don't|won't)\b[^.;]{0,50}$|(?:except|excluding|other than|i\.e\.|e\.g\.|such as|depending on)[^.;]{0,40}$", re.I)
WISH = re.compile(r"prefer|ideal|primarily|strong candidates|a plus|encourag|welcome|target", re.I)
AND_UP = re.compile(r"^[^.;]{0,30}?\b(?:or|and) (?:above|later|higher|beyond|up\b|older|greater|more advanced)|^[^.;]{0,12}\+", re.I)
AT_LEAST = re.compile(r"(?:at least|minimum|at a minimum|no less than|or above)[^.;]{0,45}$", re.I)
ALL = re.compile(r"\b(?:all|any) (?:class |college |undergraduate |academic )?(?:years|class levels|class standings?|grade levels)\b[^.;]{0,20}\b(?:welcome|encouraged|eligible|considered|can apply|may apply)", re.I)
DONE = re.compile(r"complet\w*[^.;]{0,30}$", re.I)
DONE_AFTER = re.compile(r"^[^.;,]{0,14}\bcompleted?\b", re.I)


def number(word):
    w = re.split(r"[- ]", word.lower())[0]
    return WORD.get(w) or WORD.get(w.rstrip("s"))


def class_years(title, text=""):
    """Return (named, also): the years a posting names, and other years that may still apply. ('', '') when it names none."""
    if ALL.search(text or ""):
        return "1234", ""
    sure, maybe, strict = set(), set(), False
    for body, is_title in ((title or "", True), (text or "", False)):
        for m in LIST.finditer(body):
            words = [w.group(0) for w in ONE.finditer(m["years"])]
            got = [n for n in map(number, words) if n]
            if not got:
                continue
            before, after = body[max(0, m.start() - 90):m.start()], body[m.end():m.end() + 90]
            plain_name = bool(re.match(NAME, words[0], re.I))
            whole = m.group(0).lower()
            when = re.findall(WHEN, whole)
            if OTHER_JOB.search(after) or NOT_OPEN.search(before):
                continue
            if plain_name:
                word = words[0].lower()
                plural = word.endswith("s") or word == "freshmen"
                alone = len(set(got)) == 1 and not when and not re.match(r"^\W*(?:standing|year\b|status|class\b|in (?:college|good)|at an?\b|pursuing|student|intern\b|undergrad)", after, re.I) \
                    and not re.search(r"(?:college|undergrad\w*|university)\W*$", before, re.I)
                if alone and not (plural and got[0] < 4) and not (got[0] == 2):
                    continue  # "junior" or "senior" by itself is nearly always a job level
                if not is_title and min(got) > 2 and not STUDENT.search(before[-80:] + after[:80]) and not when and not re.match(r"\s*years?\b", after, re.I):
                    continue
                if is_title and got[0] >= 3 and not when and len(set(got)) == 1:
                    continue
                if re.match(r"\s*(?:law|j\.?d|ph\.?d|mba|medical)\b", after, re.I):
                    continue
            else:
                if ADVANCED.search(before[-45:] + after[:35]):
                    continue
                if "year" not in m.group(0).lower() and not re.match(r"^\W*years?\b", after, re.I):
                    continue
                if not is_title and not re.search(r"student|undergrad|bachelor|of (?:study|studies|college|university|your|their|an?\b)|degree|universit|enrolled|studying|internship|college", before[-45:] + after[:45], re.I):
                    continue
                if got[0] == 1 and not is_title and not re.search(r"student|undergrad|college", after[:30], re.I):
                    continue
            if len(got) > 1 and re.search(r"\b(?:to|through)\b|[-–]", m["years"].replace("-year", "")):
                got = range(min(got), max(got) + 1)
            up = AND_UP.search(after) or AT_LEAST.search(before)
            finished = DONE.search(before[-34:]) or DONE_AFTER.search(after)
            rising = any(w in ("rising", "entering", "upcoming", "incoming") for w in when) or bool(re.search(r"\b(?:rising|entering|upcoming|incoming)\b[^.;,]{0,20}$", before, re.I))
            now = "current" in " ".join(when)
            if rising and not finished:
                here = {n - 1 for n in got}
            else:
                here = set(got)
                if not now and not finished and not is_title:
                    maybe |= {n - 1 for n in got if n > 1}  # "junior standing" may mean by the summer
            if up:
                here |= set(range(min(here), 5))
            sure |= here
            if not WISH.search(before[-60:] + after[:40]):
                strict = True
    if not sure:
        return "", ""
    if not strict:
        maybe |= {1, 2, 3, 4}
    show = lambda s: "".join(str(n) for n in sorted(s) if 1 <= n <= 4)
    return (show(sure), show(maybe - sure)) if show(sure) else ("", "")
