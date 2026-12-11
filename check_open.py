"""Drop internships whose postings have closed.

Usage: python3 -I check_open.py internships.json [report.json]

Asks each job site directly whether the posting still exists:
  Greenhouse, Lever, Ashby and Workday through their public job APIs,
  every other site by loading the page and looking for a 404 or a clear
  "no longer accepting applications" message.
A role is removed only on a clear "closed" answer. Timeouts, blocks and
errors keep the role. If more than a quarter of roles look closed, the
check is assumed broken and nothing is removed.
"""
import html
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from urllib.parse import urlparse

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
_CA = next((f for f in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt") if os.path.exists(f)), None)
CTX = ssl.create_default_context(cafile=_CA) if _CA else ssl.create_default_context()
CLOSED_TEXT = re.compile(
    r"no longer accepting applications|"
    r"(this|the) (job|position|posting|requisition|opportunity) (is no longer available|has (been )?(closed|expired|filled)|is closed)|"
    r"job (posting )?(has )?expired|this posting is closed",
    re.I)


WORKDAY = threading.Semaphore(2)
ASHBY_LOCK = threading.Lock()
DEADLINE = 1200  # seconds for the whole check; anything slower counts as unknown


def get(url, accept="text/html", data=None):
    """Return (status, body). status None means we could not tell."""
    headers = {"User-Agent": UA, "Accept": accept}
    if data is not None:
        headers["Content-Type"] = "application/json"
    lock = WORKDAY if "myworkdayjobs.com" in url else None
    for attempt in range(4):
        try:
            if lock:
                lock.acquire()
            req = urllib.request.Request(url, headers=headers, data=data)
            with urllib.request.urlopen(req, timeout=12, context=CTX) as r:
                return r.status, r.read(400_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 3:
                time.sleep(5 * 2 ** attempt)
                continue
            return e.code, ""
        except Exception:
            return None, ""
        finally:
            if lock:
                time.sleep(0.6)
                lock.release()
    return None, ""


ASHBY = {}
MODES = {}  # url -> o/h/r when the job site says


def ashby_jobs(org):
    with ASHBY_LOCK:
        if org not in ASHBY:
            st, body = get(f"https://api.ashbyhq.com/posting-api/job-board/{org}", "application/json")
            try:
                ASHBY[org] = {j["id"]: (j.get("descriptionPlain") or j.get("descriptionHtml") or "")
                              for j in json.loads(body)["jobs"]} if st == 200 else None
            except Exception:
                ASHBY[org] = None
        return ASHBY[org]


def plain(raw):
    """HTML (possibly escaped twice, as Greenhouse sends it) to plain text."""
    t = html.unescape(raw or "")
    if "&lt;" in t or "&amp;" in t:
        t = html.unescape(t)
    t = re.sub(r"<(script|style).*?</\1>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def status(url):
    """Return (state, text): state is 'open', 'closed' or 'unknown'; text is the posting text when we got it."""
    u = urlparse(url)
    host, parts = u.netloc.lower(), [p for p in u.path.split("/") if p]
    if "greenhouse.io" in host:
        m = re.search(r"greenhouse\.io/(?:embed/job_app\?for=)?([^/?#]+)/jobs/(\d+)", url)
        if m:
            st, body = get(f"https://boards-api.greenhouse.io/v1/boards/{m[1]}/jobs/{m[2]}", "application/json")
            if st == 200:
                try:
                    return "open", plain(json.loads(body).get("content", ""))
                except Exception:
                    return "open", ""
            return ("closed" if st == 404 else "unknown"), ""
    if host == "jobs.lever.co" and len(parts) >= 2:
        st, body = get(f"https://api.lever.co/v0/postings/{parts[0]}/{parts[1]}", "application/json")
        if st == 200:
            try:
                d = json.loads(body)
                return "open", plain(" ".join([d.get("description", "")] + [l.get("text", "") + " " + l.get("content", "") for l in d.get("lists", [])] + [d.get("additional", "")]))
            except Exception:
                return "open", ""
        return ("closed" if st == 404 else "unknown"), ""
    if host == "jobs.ashbyhq.com" and len(parts) >= 2:
        jobs = ashby_jobs(parts[0])
        if jobs is None:
            return "unknown", ""
        return ("open", plain(jobs[parts[1]])) if parts[1] in jobs else ("closed", "")
    if "myworkdayjobs.com" in host and "job" in parts:
        tenant = host.split(".")[0]
        site = [p for p in parts[:parts.index("job")] if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", p)]
        if site:
            rest = "/".join(parts[parts.index("job") + 1:])
            st, body = get(f"https://{host}/wday/cxs/{tenant}/{site[-1]}/job/{rest}", "application/json")
            if st in (404, 410):
                return "closed", ""
            if st == 200:
                try:
                    info = json.loads(body).get("jobPostingInfo") or {}
                    if info.get("id") or info.get("title"):
                        return "open", plain(info.get("jobDescription", ""))
                except Exception:
                    pass
            return "unknown", ""
    if host == "jobs.smartrecruiters.com" and len(parts) >= 2 and re.match(r"\d+", parts[1]):
        pid = re.match(r"\d+", parts[1])[0]
        st, body = get(f"https://api.smartrecruiters.com/v1/companies/{parts[0]}/postings/{pid}", "application/json")
        if st in (404, 410):
            return "closed", ""
        if st == 200:
            try:
                d = json.loads(body)
                if d.get("active") is False:
                    return "closed", ""
                loc = d.get("location") or {}
                MODES[url] = "r" if loc.get("remote") else "h" if loc.get("hybrid") else "o"
                return "open", plain(" ".join(v.get("text", "") for v in (d.get("jobAd") or {}).get("sections", {}).values()))
            except Exception:
                return "open", ""
        return "unknown", ""
    if "oraclecloud.com" in host and "job" in parts and "sites" in parts:
        site, jid = parts[parts.index("sites") + 1], parts[parts.index("job") + 1]
        st, body = get(f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails"
                       f"?expand=all&onlyData=true&finder=ById;Id=%22{jid}%22,siteNumber={site}", "application/json")
        if st == 200:
            try:
                items = json.loads(body).get("items") or []
            except Exception:
                return "unknown", ""
            if not items:
                return "closed", ""
            it = items[0]
            wt = (it.get("WorkplaceType") or "").lower()
            if wt:
                MODES[url] = "r" if "remote" in wt else "h" if "hybrid" in wt else "o"
            return "open", plain(" ".join(it.get(k) or "" for k in ("ExternalDescriptionStr", "ExternalResponsibilitiesStr", "ExternalQualificationsStr")))
        return "unknown", ""
    st, body = get(url)
    if st in (404, 410) and u.query:
        st, body = get(url.split("?")[0])
    if st in (404, 410):
        return "closed", ""
    if st == 200:
        text = plain(body)
        return ("closed" if CLOSED_TEXT.search(text) else "open"), text
    return "unknown", ""


CITIZEN = re.compile(
    r"(must|required to|need to|should) (be|hold) (a )?(u\.?s\.?|united states) citizen|"
    r"(u\.?s\.?|united states) citizenship (is )?(required|mandatory|needed)|requires? (u\.?s\.?|united states) citizenship|"
    r"(active|current|obtain|eligib\w* (for|to obtain)|able to obtain|ability to obtain|maintain) (an? )?(dod |u\.?s\.? )?(government )?(security )?clearance|"
    r"\bsecret clearance|\bts/sci\b|\btop secret\b|\bonly (u\.?s\.?|united states) citizens", re.I)
NO_SPONSOR = re.compile(
    r"\b(not|unable to|cannot|can not|won'?t|will not|does not|do not|are not able to|is not able to) (be able to )?(offer|provide|support|sponsor)\w*( an?)? ?(h-?1b |visa |employment |immigration |work )?(sponsorship|sponsor\w*)|"
    r"\b(not|unable to|cannot|can not|won'?t|will not|does not|do not|are not able to|is not able to|is unable to|are unable to) (be able to )?(offer|provide|support|sponsor)\w*[^.]{0,40}?sponsorship|"
    r"\b(not|cannot|won'?t|will not|does not|do not|is unable to|are unable to|unable to|not able to) sponsor\b|"
    r"\bnot (be )?(available|open) to (students|candidates|applicants|individuals|those|anyone)[^.]{0,30}?(visa|sponsorship)|"
    r"\bsponsorship\b[^.]{0,60}?\b(is|are|will) not (be )?(available|offered|provided|considered)|\bno visa sponsorships?\b|"
    r"\b(unable|not able) to sponsor|\bsponsorship (is|will) not (be )?(available|offered|provided)|\bno (visa |immigration )?sponsorship|"
    r"\bwithout (the )?(need for )?(current or future |now or in the future |future )?(visa |employment |immigration )?sponsorship(?! for an? export)|"
    r"\bno sponsorship\b", re.I)
HYBRID = re.compile(r"\bhybrid (role|position|work|schedule|model|arrangement|opportunity|internship|work environment)|\b(this|the) (role|position|internship) is hybrid|\(hybrid\)|"
                    r"\b\d (days?|times) (a|per) week (in|on)[ -](the )?(office|site)|\bin[- ]office \d (days|times)", re.I)
REMOTE = re.compile(r"\b(this|the) (role|position|internship) is (fully |100% )?remote|\bfully remote\b|\b100% remote\b|\bremote (internship|position|role)\b", re.I)
GRAD = re.compile(r"graduat\w*[^.]{0,80}?((?:19|20)\d\d)(?:[^.]{0,40}?((?:19|20)\d\d))?", re.I)


PERSONS = re.compile(r"permanent resident|green card|asylum|asylee|refugee|u\.s\. person|protected individual|national", re.I)


def analyze(text):
    """Flags from posting text: c = US citizens only, p = US citizens or green card holders (export control),
    n = no visa sponsorship; plus graduation years asked for."""
    flags = ""
    m = CITIZEN.search(text)
    if m:
        near = text[max(0, m.start() - 60):m.end() + 160]
        clearance = re.search(r"clearance|ts/sci|top secret|classified", m.group(0) + text[m.end():m.end() + 40], re.I)
        flags += "p" if PERSONS.search(near) and not clearance else "c"
    elif re.search(r"\bmust be (a )?u\.?s\.? persons?\b|\bu\.?s\.? persons? (only|status is required)|\bitar\b|international traffic in arms", text, re.I):
        flags += "p"
    if NO_SPONSOR.search(text):
        flags += "n"
    years = set()
    for g in GRAD.finditer(text):
        ys = [int(y) for y in g.groups() if y]
        if all(2026 <= y <= 2032 for y in ys):
            years.update(range(min(ys), max(ys) + 1))
    return flags, sorted(years)


def main():
    path = sys.argv[1]
    report = sys.argv[2] if len(sys.argv) > 2 else None
    data = json.load(open(path, encoding="utf-8"))
    rows = data["rows"]
    slow = ThreadPoolExecutor(max_workers=2)    # Workday rate limits, so it gets its own small lane
    fast = ThreadPoolExecutor(max_workers=24)
    futures = [(slow if "myworkdayjobs.com" in r[6] else fast).submit(status, r[5]) for r in rows]
    wait(futures, timeout=DEADLINE)
    answers = [f.result() if f.done() and not f.exception() else ("unknown", "") for f in futures]
    results = [a[0] for a in answers]
    read = 0
    for r, (st, text) in zip(rows, answers):
        if st == "open" and len(text) > 300:
            read += 1
            flags, years = analyze(text)
            r[4] = "".join(sorted(set(re.sub("[cnp]", "", r[4]) + flags)))
            while len(r) < 9:
                r.append(None)
            extra = dict(r[8] or {})
            extra.pop("gy", None)
            if years:
                extra["gy"] = years
            r[8] = extra or None
    for r, (st, text) in zip(rows, answers):
        if r[5] not in MODES and st == "open" and text and not (r[8] or {}).get("m"):
            if HYBRID.search(text):
                MODES[r[5]] = "h"
            elif REMOTE.search(text):
                MODES[r[5]] = "r"
    for r in rows:
        if r[5] in MODES:
            while len(r) < 9:
                r.append(None)
            r[8] = {**(r[8] or {}), "m": MODES[r[5]]}
    print(f"read {read} postings for citizenship, sponsorship and graduation year")
    closed = [r for r, s in zip(rows, results) if s == "closed"]
    counts = {k: results.count(k) for k in ("open", "closed", "unknown")}
    print(f"open {counts['open']}  closed {counts['closed']}  unknown {counts['unknown']}")
    if len(closed) > len(rows) / 4:
        print("Too many look closed; the check is probably being blocked. Keeping every role.", file=sys.stderr)
        sys.stdout.flush(); os._exit(2)
    data["rows"] = [r for r, s in zip(rows, results) if s != "closed"]
    data["checked"] = data.get("updated")
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if report:
        unsure = {}
        for r, st in zip(rows, results):
            if st == "unknown":
                unsure[r[6]] = unsure.get(r[6], 0) + 1
        json.dump({"counts": counts, "read": read, "removed": [[r[0], r[1], r[5]] for r in closed],
                   "unsure_by_site": dict(sorted(unsure.items(), key=lambda kv: -kv[1]))},
                  open(report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)
