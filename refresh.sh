#!/bin/sh
# Rebuild internships.json for Internship Scout from the latest SimplifyJobs list.
# Exits non zero (and leaves the old file in place) if the download or parse looks wrong.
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

mv "$TMP/internships.json" "$DIR/internships.json"
echo "OK $COUNT roles"
