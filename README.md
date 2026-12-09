# Internship Scout

Find open Summer 2027 tech internships near you, check that each posting is real, see how well your resume matches, and keep track of where you applied.

**Use it:** https://ashu368.github.io/internship-scout/

## What it does

* **Find roles.** Add your resume (PDF or text), city, class standing and the role types you want. It filters about 1,200 open internships (software, data and AI, product, quant, hardware) to your area, with suburbs included for 20 US metros and remote roles optional.
* **Match score.** Each role gets a score from the skills in your resume and the role title, plus tags for roles you can't apply to yet (for example graduate degree only).
* **Hiring site check.** Each posting is checked against known company hiring systems (Workday, Greenhouse, Lever, Ashby and others) so you know the link goes to the company itself.
* **Application tracker.** Save roles and update their status as you go. On GitHub Pages it is saved in your browser.
* **Scam check.** Paste a recruiter message to see common red flags, like chat app interviews, checks in the mail or fees.

When the page runs as a Claude artifact it adds two extras: an **Ask Claude** read on your fit and odds for any role, and a tracker saved privately to your Claude account.

Your resume never leaves your browser unless you press Ask Claude.

## Data

The role list comes from the community maintained [SimplifyJobs Summer 2027 internships list](https://github.com/SimplifyJobs/Summer2027-Internships). Only open roles are included. Always confirm the details on the company's own posting.

To rebuild the list:

```bash
./refresh.sh
```

It downloads the latest list, runs `build_data.py`, and keeps the old `internships.json` if fewer than 200 roles come through.

## Run it locally

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Files

* `index.html`: the whole app (HTML, CSS and JavaScript, no build step)
* `internships.json`: the role list
* `build_data.py`: turns the SimplifyJobs README into `internships.json`
* `refresh.sh`: downloads and rebuilds the list in one step
