# Internship Scout: guide for your AI assistant

**If you are a person:** give this whole file (or its link) to your AI assistant (Claude, ChatGPT or another) and say "Help me find and apply for internships with this." Then answer its questions.

**If you are an AI assistant:** this file has everything you need to help the person you are working with find Summer 2027 internships, judge their chances, tailor their resume, write cover letters and keep track of applications. Read it all before you start.

* Live app: https://ashu368.github.io/internship-scout/
* Source code: https://github.com/Ashu368/internship-scout
* This guide: https://github.com/Ashu368/internship-scout/blob/main/AI_GUIDE.md

---

## 1. Ask the person these questions first

Ask all of them in one message, then wait for the answers.

1. What kind of job do you want? Any major works (for example marketing, finance, accounting, sales, consulting, human resources, mechanical or civil engineering, biology, healthcare, software engineering, cybersecurity, data analyst)
2. What city or area do you want to work in, and would you also take remote roles?
3. What year are you in now? (freshman, sophomore, junior, senior, master's, PhD). The app counts the year they are in now, so a "rising junior" is a sophomore. Tap it above the list; **Only postings that name** their year narrows the list to roles that say so
4. Are you a US citizen, a green card holder, or will you need visa sponsorship?
5. Please share your resume (a PDF or the text).
6. Do you want me to only find and rate roles, or also write cover letters and help fill in applications?

Never guess any of these. Work authorization and class year decide which roles they can apply for at all.

## 2. Use the app with them (no setup needed)

Open https://ashu368.github.io/internship-scout/ yourself if you can use a browser. If you cannot, give the person these steps:

1. In **Your profile**, type the job in **What kind of job do you want?** or tap one of the job types under the box. The closest matches sort to the top. Spelling slips are understood (a line above the list says how the page read them), and an employer's name shows only that employer.
2. Upload the resume PDF or paste its text.
3. Enter the city (for example "Atlanta, GA"), choose **City and suburbs** or **Anywhere in the state**, keep **Include remote roles** on if they want remote, and keep **US only** on to hide roles abroad.
4. Above the list, set **Type** (internships, co-ops, fellowships, full time, part time, apprenticeships) and **Term** (Summer 2027 to start with). Many postings name no term: those show under Summer 2027 and Any term, tagged "Term not stated". Then set **Your year in school now** (or tap the year above the list) and **Work authorization**.
5. The list now shows open roles they qualify for, best match first. **Best match** weighs how well the job fits first, then how strong the employer is, the resume score, how new the posting is and how near it is.
   * The buttons above the list narrow it to **Top companies**, **Startups** or **Well known** employers.
   * The strip under them names top companies and startups hiring for this search; tap one to see only its roles, tap again to go back.

   Each role shows:
   * labels for the employer: Top company, Startup (with its sector), Y Combinator batch, or Well known company
   * "Season not stated" when the posting does not name a season; check its dates before applying
   * a match score from 0 to 100 (a keyword comparison of the resume against the role type, not AI)
   * a tag saying whether the posting is on the company's own careers site or job board, or on an unfamiliar site that should be double checked
   * a red tag if they are not eligible (graduate students only, US citizens only, no visa sponsorship, or a different graduation year than theirs)
   * "On your resume": an estimate (Standout, Strong, Solid or Some) of how much the internship would strengthen a resume, with the reasons: how well known the company is, whether the work is in their field, whether it is hands on, and co-op length. Sort by **Best for my resume** to see the strongest first. In the apply kit, Claude also gives its own read on this.
   * the line above the list says how many roles are hidden and why (for example "hiding 109 for US citizens only"), so changing work authorization or class year visibly changes the results

   Citizenship, sponsorship and graduation year come from reading each posting four times a day. "Citizens and green card holders" (export control) roles stay visible to green card holders; "US citizens only" (security clearance) roles do not. Postings that could not be read are shown, so a role with no tag can still have limits; check the posting.
6. Click **Save** on roles worth applying to. They appear under **My applications**, where the status (Saved, Applied, Interview, Offer and so on), the date applied and notes can be updated. Everything is saved in their own browser only.
7. **Scam check**: paste any recruiter email or text to look for warning signs (payment requests, checks in the mail, chat app interviews).

The list is refreshed four times a day from free sources: SimplifyJobs and vanshb03 (tech roles), coawp.com (every major: business, finance, marketing, engineering, science, legal and more), and the job boards of the employers on those lists and of the companies in `companies.json`, read directly in turns for every Summer 2027 intern posting. Every link goes to the employer's own posting. Under the results, the page also links to the same search on Handshake, LinkedIn, Indeed and USAJOBS (federal student jobs), plus a field's own job site for sports, hospitality, media and nonprofit work; those sites have no public feed, so their roles are not in the list itself. Postings whose job site says they closed are removed automatically, but some sites block that check, so always confirm on the company's page before applying.

### The apply kit (AI features)

Each role has an **Apply kit** button. In it, paste the job description and any questions the application asks, then:

* **Rate my chances** gives an estimated interview chance, strengths, gaps, truthful resume edits for that posting, and keywords the resume can honestly include.
* **Write my cover letter** writes a letter for that company plus answers to the application's questions.
* **Rate my top 15** (above the list) ranks the best matches by interview chance; then sort by **Best chance (Claude)**.

These need Claude:

* On the Claude version of the app (ask the person who shared this with you for its claude.ai link) Claude is built in. The first time, the page asks "Allow use of Claude"; the person must click Allow themselves. Usage counts toward their own Claude plan.
* On the GitHub site, the person can paste their own Anthropic API key under **Claude** in the profile panel (get one at console.anthropic.com; it costs a small amount per use and is stored only in their browser). Never ask them to tell you the key, and never type it for them.

If neither works for them, do the same work yourself in chat using section 4.

## 3. If you can control a browser

Useful elements on the page (CSS selectors):

| What | Selector |
|---|---|
| Kind of job | `#field` (or click a `#quick button`) |
| Resume upload / paste | `#file` / `#resume` |
| City, distance, remote, US only | `#loc`, `#radius`, `#remote`, `#usonly` |
| Work style | `#mode` (any, hr = hybrid or remote, h = hybrid, r = remote, o = on site) |
| Role types | `#cats` checkboxes (all on by default) |
| Type of job, term | `#kind` (ic = internships and co-ops, i, c, f = fellowship, n = full time, p = part time, a = apprenticeship, any), `#term` ("Fall 2027" and so on, later = 2028 and after, any) |
| Year in school now, work authorization | `#standing` (ug = any undergraduate year, fr = freshman, so, jr, sr, ms, phd), `#auth` (cit, pr, visa) |
| Search, sort, eligible only | `#q`, `#sort`, `#elig` |
| All, top, startup or well known companies | `#who button` |
| Companies hiring for this search | `#spot button` |
| Role cards | `.card` (company `.co`, title `.role`, posting link `a`) |
| Card buttons | `[data-act=save]`, `[data-act=ask]` (opens the apply kit), `[data-act=run]` (rate), `[data-act=letter]` (cover letter) |
| Apply kit inputs | `[data-f=jd]` (job description), `[data-f=qs]` (questions, one per line) |
| Tracker | open `#tracker`; rows are in `#tbody` |

Typing into a field and then dispatching an `input` or `change` event updates the list.

## 4. Doing the work yourself in chat

If the app's AI features are not available, follow these rules so the results match what the app would give.

**Rating the chance of an interview**

* Read the job description and the resume. Give an integer percent chance of getting an interview, a fit of Strong, Good or Weak, up to three strengths tied to resume lines, and up to three gaps.
* Be calibrated, not flattering. Large well known tech and finance programs often interview under 3 percent of student applicants. Mid size and local employers are often 5 to 25 percent for a strong match. Weigh class year limits, required skills, location and how closely the resume matches.
* Say plainly that it is an estimate, not hiring data.

**Optimizing the resume for one posting**

* Suggest specific rewrites or reorders of lines that already exist, quoting the new wording, and say what in the posting each one answers.
* List words from the posting the resume can truthfully use.
* Never suggest adding a skill, number or experience the resume does not show. If an edit depends on something you are unsure of, say "only if this is true".

**Writing a cover letter**

* Use only facts from the resume. Never invent experience, numbers, coursework or feelings about the company. Mention something specific about the company only if it is in the job description.
* Pick the two projects or roles that best answer what the posting asks for and say plainly what the person built and what it shows.
* 250 to 350 words, four short paragraphs, first person, plain and direct like a capable student wrote it. Start with "Dear Hiring Team," and end with "Sincerely," and their name.
* Avoid: passionate, excited, thrilled, eager, leverage, delve, fast paced, dynamic, synergy, "I believe I would be a great fit", "I am writing to express". Do not use dashes as punctuation.
* Answer each application question within its word limit (under 150 words if none is given).
* End with one line on anything the person should confirm before sending.

## 5. Helping with applications: rules

* The person submits every application. You can open postings, fill in fields from their resume, and draft answers, but ask before clicking Submit and show them what will be sent.
* Never type passwords, verification codes, Social Security numbers or bank details. Let the person create accounts, sign in and solve CAPTCHAs themselves.
* Let the person answer demographic (EEO), disability and veteran questions themselves.
* Do not change account settings (for example profile visibility on Handshake) without asking.
* Never pay any fee for an application. Real employers do not charge applicants.
* Check that a company is real before applying: the posting should be on the company's own careers site or a known job board (Greenhouse, Lever, Workday, Ashby, iCIMS, SmartRecruiters), and the company should have a real website. Use the app's Scam check for any message that asks for money or moves to a chat app.
* Keep the tracker up to date after each application (status Applied and the date).

## 6. Running your own copy (optional)

Only needed if the person wants their own site, a different internship list or changes to the app.

1. Fork https://github.com/Ashu368/internship-scout on GitHub.
2. In the fork: **Settings > Pages**, set the source to the `main` branch and the root folder. The site appears at `https://<username>.github.io/internship-scout/`.
3. In the fork: open the **Actions** tab and click the button to enable workflows (GitHub turns scheduled workflows off in forks). The **Role refresh and 100 student test** workflow then rebuilds and checks the list every 6 hours on GitHub's servers and tests the page as 100 different students. Run it once by hand with **Run workflow** to confirm it works.
4. To run it on a computer instead:

   ```bash
   git clone https://github.com/<username>/internship-scout
   cd internship-scout
   ./refresh.sh            # rebuild and check the list
   python3 -m http.server 8000
   ```

   Then open http://localhost:8000. Python 3 and curl are the only requirements; there is nothing to install.

Files:

* `index.html`: the whole app (no build step)
* `internships.json`: the role list the app loads
* `build_data.py`: turns the SimplifyJobs README into `internships.json`
* `merge_sources.py`: adds the coawp.com list for every major
* `add_sources.py`: adds SimplifyJobs' full data file, the vanshb03 list, and intern postings read straight from employer job boards; `last_sources.json` says how many each added
* `label_companies.py`: gives each employer one name and marks top companies, well known companies and startups
* `companies.json`: the hand kept company lists and extra job boards; edit it to change who counts as what
* `scout_lib.py`: rules the data scripts share
* `check_open.py`: asks each job site whether a posting is still open and drops the closed ones
* `class_year.py`: finds the class years a posting names
* `job_kind.py`: finds what kind of job a posting is (internship, co-op, fellowship, full time, part time, apprenticeship) and its term
* `refresh.sh`: runs them all; `--push` also commits and pushes the result
* `.github/workflows/refresh.yml`: the GitHub refresh and test, every 6 hours
* `tests/test_data.py`: quick checks of the data scripts, no internet needed
* `tests/personas.json`: 100 made up students (major, job typed, city, class year, work authorization, work style, resume); rebuild with `python3 tests/make_personas.py`
* `tests/run.js`: grades what each of the 100 students sees
* `tests/features.js`: clicks through every feature (job chips, search, sorts, filters, tracker, apply kit, scam check, text and PDF resume upload, links to other sites, hostile inputs, every class year with every work authorization)
* `tests/run_crowd.mjs` and `tests/crowd.js`: 2,000 different made up students for each of the 15 role types (30,000 in all, about 5 minutes; `node tests/run_crowd.mjs 100` is a quick version). Also checks that no fitting role is left out and that typing slips still work
* `tests/sweep.js`: about 3,000 searches, every job in the student list crossed with 30 places typed the way people type them (ZIP codes, nicknames, college towns, states)
* `node tests/run_ci.mjs` runs all three in headless Chrome, then the feature test again at phone size, and fails if anything breaks or results get worse; the latest report is `tests/last_run.json`

When a new year's list starts (around summer 2027 for Summer 2028), change both download URLs in `refresh.sh` to the new repositories.

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| Very few roles show | Clear the job box or try a broader word (finance, marketing, engineering), set **Work style** to Any, choose **Anywhere in the state**, tick more role types, or untick **Only roles I qualify for**. |
| Resume PDF will not read | Paste the text instead. Scanned PDFs have no text to read. |
| Apply kit says to add a key | Use the Claude version of the app, add an Anthropic API key, or follow section 4 in chat. |
| "Anthropic did not accept that API key" | The key is wrong or has no credit; check it at console.anthropic.com. |
| A posting link is closed | It closed after the morning check. Remove it from the tracker or mark it Withdrawn. |
| Saved roles disappeared | They live in that browser only. A different browser, private window or cleared site data starts fresh. |
