# Internship Scout

Find open Summer 2027 internships near you in any major, check that each posting is real, see how well your resume matches, and keep track of where you applied.

**Use it:** https://ashu368.github.io/internship-scout/

> **Using an AI assistant?** Give it [AI_GUIDE.md](AI_GUIDE.md). It has everything an assistant needs to set up your profile, rate your chances, write cover letters and help you apply.

## What it does

* **Find roles.** Add your resume (PDF or text), city, class year and the role types you want. It filters roughly 10,000 open internships across 15 role types (software, data, finance and accounting, marketing, sales, business and consulting, HR, engineering, science and health, legal and more) to your area, with suburbs included for 20 US metros. Type the kind of job you want, pick on site, hybrid or remote, and roles you can't apply to (US citizens only, no visa sponsorship, other graduation years) are hidden based on your work authorization and class standing.
* **Top companies and startups.** Buttons above the list narrow it to top companies, startups or well known employers, and a strip shows which of them are hiring for the job you typed (tap one to see only its roles). Best match puts strong employers first among roles that fit you equally well, and no single company can fill the page. The company lists are in `companies.json`, so you can add or move one.
* **Type and term.** Pick internships, co-ops, fellowships, full time new graduate jobs, part time and student jobs or apprenticeships, and Winter, Spring, Summer or Fall. It starts on Summer 2027 internships and co-ops. Typing it works too ("fall marketing co-op", "new grad software engineer").
* **Class year.** Tap Freshman, Sophomore, Junior, Senior, Master's or PhD. Roles for other years are hidden, roles that name your year get an "Open to sophomores" tag, and one filter shows only those. Years come from the posting ("rising juniors", "graduating December 2027 or later") and mean the year you are in now.
* **Forgiving search.** Spelling slips in the job or the city are understood, and the page says how it read them. You can also type an employer ("goldman", "jp morgan") to see only its roles.
* **Match score.** Each role gets a score from the skills in your resume and the role title, plus tags for roles you can't apply to yet (for example graduate degree only).
* **Hiring site check.** Each posting is checked against known company hiring systems (Workday, Greenhouse, Lever, Ashby and others) so you know the link goes to the company itself.
* **Application tracker.** Save roles and update their status as you go. On GitHub Pages it is saved in your browser.
* **Scam check.** Paste a recruiter message to see common red flags, like chat app interviews, checks in the mail or fees.

* **Apply kit (Claude).** Open it on any role and paste the job description (Greenhouse and Lever postings can be pulled in with one click). Claude then:
  * estimates your chance of getting an interview, calibrated to how selective that kind of employer is,
  * lists what helps you, what holds you back, and specific truthful edits to your resume lines for that posting,
  * writes a cover letter for that company using only facts from your resume, plus answers to any questions the application asks.
* **Rate my top 15.** One click ranks your best matches by Claude's interview estimate, and you can sort by it.

### How Claude is connected

* On the Claude artifact version, Claude is built in: nothing to set up, and your tracker saves privately to your Claude account.
* On GitHub Pages, paste your own Anthropic API key under **Claude** in the profile panel. It is stored only in your browser's local storage and sent only to Anthropic (model `claude-opus-5-5`), and usage bills to your Anthropic account. Without a key, everything except the apply kit still works.

Your resume never leaves your browser unless you press Ask Claude.

## Data

The role list combines the community maintained [SimplifyJobs Summer 2027 internships list](https://github.com/SimplifyJobs/Summer2027-Internships) (tech) and the [coawp.com US internships list](https://github.com/coawp-com/US-Internships-2027) (every major, CC BY 4.0, from [coawp.com](https://coawp.com)), plus the [vanshb03 Summer 2027 list](https://github.com/vanshb03/Summer2027-Internships) and every Summer 2027 intern posting on the employer job boards (Workday, Greenhouse, Lever, Ashby, SmartRecruiters) those lists point to, plus the boards of the companies named in `companies.json`. Y Combinator companies are recognized with the [yc-oss directory](https://github.com/yc-oss/api). A posting that names no season is kept if it is recent and tagged **Season not stated**, because many of the best known employers leave the season out. Every link goes straight to the employer's own posting. Handshake, LinkedIn and Indeed offer no public feed, so the page links to the same search on those sites instead. Only open roles are included. Always confirm the details on the company's own posting.

To rebuild the list:

```bash
./refresh.sh
```

It downloads the latest list, runs `build_data.py`, `merge_sources.py`, `add_sources.py` and `label_companies.py`, and keeps the old `internships.json` if fewer than 200 roles come through. Then `check_open.py` asks each job site whether every posting is still open:

* Greenhouse, Lever, Ashby and Workday through their public job APIs
* every other site by loading the page and looking for a 404 or a clear "no longer accepting applications" message

A role is removed only on a clear closed answer; timeouts and blocked requests keep it. If more than a quarter of roles look closed, the check assumes it is being blocked and removes nothing. What it removed is written to `last_check.json`.

`./refresh.sh --push` also commits the new data and pushes it, so the GitHub Pages site updates. The live site is refreshed every 6 hours by the GitHub Actions workflow in `.github/workflows/refresh.yml`, which runs on GitHub's servers and then tests the page as 100 different students (`node tests/run_ci.mjs`, report in `tests/last_run.json`) and 1,500 more, 100 for each role type. In a fork, enable it once in the Actions tab.

## Run it locally

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Files

* `index.html`: the whole app (HTML, CSS and JavaScript, no build step)
* `internships.json`: the role list
* `build_data.py`: turns the SimplifyJobs README into `internships.json`
* `merge_sources.py`: adds the coawp.com list for every major
* `add_sources.py`: adds SimplifyJobs' full data file, the vanshb03 list, and intern postings read from employer job boards
* `label_companies.py`: gives each employer one name and marks top companies, well known companies and startups
* `companies.json`: the hand kept list of top companies, well known companies and startups, and extra job boards to read. Edit this to change who counts as what
* `scout_lib.py`: rules the data scripts share (which titles and places count, how repeats are found)
* `check_open.py`: drops postings whose job site says they have closed
* `class_year.py`: finds the class years a posting names
* `job_kind.py`: finds what kind of job a posting is and which term it is for; terms that are over drop out by themselves
* `last_check.json`: what the latest check found and removed
* `refresh.sh`: downloads, rebuilds and checks the list in one step
* `.github/workflows/refresh.yml`: refreshes the list and runs the 100 student test every 6 hours on GitHub
* `tests/`: the 100 test students, the test runner, a crowd test (`node tests/run_crowd.mjs` sends 2,000 made up students through the page for each of the 15 role types), and `test_data.py` (quick checks of the data scripts, no internet needed)
* `AI_GUIDE.md`: instructions to hand to an AI assistant
