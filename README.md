# Internship Scout

Find open Summer 2027 tech internships near you, check that each posting is real, see how well your resume matches, and keep track of where you applied.

**Use it:** https://ashu368.github.io/internship-scout/

> **Using an AI assistant?** Give it [AI_GUIDE.md](AI_GUIDE.md). It has everything an assistant needs to set up your profile, rate your chances, write cover letters and help you apply.

## What it does

* **Find roles.** Add your resume (PDF or text), city, class standing and the role types you want. It filters about 1,200 open internships (software, data and AI, product, quant, hardware) to your area, with suburbs included for 20 US metros and remote roles optional.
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

The role list comes from the community maintained [SimplifyJobs Summer 2027 internships list](https://github.com/SimplifyJobs/Summer2027-Internships). Only open roles are included. Always confirm the details on the company's own posting.

To rebuild the list:

```bash
./refresh.sh
```

It downloads the latest list, runs `build_data.py`, and keeps the old `internships.json` if fewer than 200 roles come through. Then `check_open.py` asks each job site whether every posting is still open:

* Greenhouse, Lever, Ashby and Workday through their public job APIs
* every other site by loading the page and looking for a 404 or a clear "no longer accepting applications" message

A role is removed only on a clear closed answer; timeouts and blocked requests keep it. If more than a quarter of roles look closed, the check assumes it is being blocked and removes nothing. What it removed is written to `last_check.json`.

`./refresh.sh --push` also commits the new data and pushes it, so the GitHub Pages site updates. The live site is refreshed every morning by the GitHub Actions workflow in `.github/workflows/refresh.yml`, which runs on GitHub's servers. In a fork, enable it once in the Actions tab.

## Run it locally

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Files

* `index.html`: the whole app (HTML, CSS and JavaScript, no build step)
* `internships.json`: the role list
* `build_data.py`: turns the SimplifyJobs README into `internships.json`
* `check_open.py`: drops postings whose job site says they have closed
* `last_check.json`: what the latest check found and removed
* `refresh.sh`: downloads, rebuilds and checks the list in one step
* `.github/workflows/refresh.yml`: runs `refresh.sh --push` every morning on GitHub
* `AI_GUIDE.md`: instructions to hand to an AI assistant
