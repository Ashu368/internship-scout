#!/bin/sh
# Rebuild internships.json for Internship Scout from the latest SimplifyJobs list (tech), the coawp.com
# list (every major: business, finance, marketing, engineering, science and more) and employers' own job
# boards, label the top companies and startups, then ask each job site whether the posting is still open
# and drop closed ones.
# Exits non zero (and leaves the old file in place) if the download or parse looks wrong.
# With --push, also commits the new data and pushes it so the GitHub Pages site updates.
set -eu
DIR="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

curl -sfL --max-time 60 -o "$TMP/README.md" \
  https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/README.md

python3 -I "$DIR/build_data.py" "$TMP/README.md" "$TMP/internships.json"

COUNT=$(python3 -I -c "import json,sys; print(len(json.load(open(sys.argv[1]))['rows']))" "$TMP/internships.json")
if [ "$COUNT" -lt 200 ]; then
  echo "Only $COUNT roles parsed; keeping the old file." >&2
  exit 1
fi

# Internships for every major. If this download fails, the tech list is still used.
if curl -sfL --max-time 90 -o "$TMP/coawp.json" \
  https://raw.githubusercontent.com/coawp-com/US-Internships-2027/main/listings.json; then
  python3 -I "$DIR/merge_sources.py" "$TMP/internships.json" "$TMP/coawp.json" || echo "All majors list skipped." >&2
else
  echo "All majors list could not be downloaded; using the tech list only." >&2
fi

# More roles: SimplifyJobs' full data file, the vanshb03 list, and every intern posting on the
# employer job boards already in the list. Each part is skipped if it fails.
curl -sfL --max-time 90 -o "$TMP/simplify.json" \
  https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json || echo "[]" > "$TMP/simplify.json"
curl -sfL --max-time 90 -o "$TMP/vansh.json" \
  https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/dev/.github/scripts/listings.json || echo "[]" > "$TMP/vansh.json"
# SimplifyJobs' new grad list only tells us which job boards exist, so internships are found on them early.
curl -sfL --max-time 90 -o "$TMP/new_grad.json" \
  https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json || echo "[]" > "$TMP/new_grad.json"
cp "$TMP/internships.json" "$TMP/before_more.json"
if ! python3 -I "$DIR/add_sources.py" "$TMP/internships.json" "$TMP/simplify.json" "$TMP/vansh.json" "$DIR/last_sources.json" \
  "$TMP/new_grad.json" "$DIR/internships.json"; then
  echo "Extra sources skipped." >&2
  cp "$TMP/before_more.json" "$TMP/internships.json"
fi

# Label top companies, well known employers and startups, and fold repeats together.
curl -sfL --max-time 90 -o "$TMP/yc.json" \
  https://raw.githubusercontent.com/yc-oss/api/main/companies/all.json || echo "[]" > "$TMP/yc.json"
python3 -I "$DIR/label_companies.py" "$TMP/internships.json" "$TMP/yc.json" || echo "Company labels skipped." >&2

# The open check only removes roles; if it fails, the unchecked list is still used.
if ! python3 -I "$DIR/check_open.py" "$TMP/internships.json" "$DIR/last_check.json" "$DIR/internships.json"; then
  echo "Open check skipped; using the list without it." >&2
fi

mv "$TMP/internships.json" "$DIR/internships.json"
FINAL=$(python3 -I -c "import json,sys; print(len(json.load(open(sys.argv[1]))['rows']))" "$DIR/internships.json")
echo "OK $FINAL roles"

if [ "${1:-}" = "--push" ]; then
  cd "$DIR"
  git add internships.json
  [ -f last_check.json ] && git add last_check.json; [ -f last_sources.json ] && git add last_sources.json
  if git diff --cached --quiet; then
    echo "No change to push."
  else
    git commit -q -m "Data refresh: $FINAL open roles"
    git pull -q --rebase -X theirs || git pull -q --rebase
    git push -q
    echo "Pushed to GitHub."
  fi
fi
