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


def ashby_ids(org):
    with ASHBY_LOCK:
        return _ashby_ids(org)


def _ashby_ids(org):
    if org not in ASHBY:
        st, body = get(f"https://api.ashbyhq.com/posting-api/job-board/{org}", "application/json")
        try:
            ASHBY[org] = {j["id"] for j in json.loads(body)["jobs"]} if st == 200 else None
        except Exception:
            ASHBY[org] = None
    return ASHBY[org]


def status(url):
    """Return 'open', 'closed' or 'unknown'."""
    u = urlparse(url)
    host, parts = u.netloc.lower(), [p for p in u.path.split("/") if p]
    if "greenhouse.io" in host:
        m = re.search(r"greenhouse\.io/(?:embed/job_app\?for=)?([^/?#]+)/jobs/(\d+)", url)
        if m:
            st, _ = get(f"https://boards-api.greenhouse.io/v1/boards/{m[1]}/jobs/{m[2]}", "application/json")
            return "closed" if st == 404 else "open" if st == 200 else "unknown"
    if host == "jobs.lever.co" and len(parts) >= 2:
        st, _ = get(f"https://api.lever.co/v0/postings/{parts[0]}/{parts[1]}", "application/json")
        return "closed" if st == 404 else "open" if st == 200 else "unknown"
    if host == "jobs.ashbyhq.com" and len(parts) >= 2:
        ids = ashby_ids(parts[0])
        return "unknown" if ids is None else "open" if parts[1] in ids else "closed"
    if "myworkdayjobs.com" in host and "job" in parts:
        tenant = host.split(".")[0]
        site = [p for p in parts[:parts.index("job")] if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", p)]
        if site:
            rest = "/".join(parts[parts.index("job") + 1:])
            st, body = get(f"https://{host}/wday/cxs/{tenant}/{site[-1]}/job/{rest}", "application/json")
            if st in (404, 410):
                return "closed"
            if st == 200:
                try:
                    info = json.loads(body).get("jobPostingInfo") or {}
                    return "open" if info.get("id") or info.get("title") else "unknown"
                except Exception:
                    return "unknown"
            return "unknown"
    st, body = get(url)
    if st in (404, 410) and u.query:
        st, body = get(url.split("?")[0])
    if st in (404, 410):
        return "closed"
    if st == 200:
        return "closed" if CLOSED_TEXT.search(re.sub(r"<script.*?</script>", "", body, flags=re.S)) else "open"
    return "unknown"


def main():
    path = sys.argv[1]
    report = sys.argv[2] if len(sys.argv) > 2 else None
    data = json.load(open(path, encoding="utf-8"))
    rows = data["rows"]
    slow = ThreadPoolExecutor(max_workers=2)    # Workday rate limits, so it gets its own small lane
    fast = ThreadPoolExecutor(max_workers=24)
    futures = [(slow if "myworkdayjobs.com" in r[6] else fast).submit(status, r[5]) for r in rows]
    wait(futures, timeout=DEADLINE)
    results = [f.result() if f.done() and not f.exception() else "unknown" for f in futures]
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
        json.dump({"counts": counts, "removed": [[r[0], r[1], r[5]] for r in closed],
                   "unsure_by_site": dict(sorted(unsure.items(), key=lambda kv: -kv[1]))},
                  open(report, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)
