#!/usr/bin/env bash
# Commits the data files. Tries again when something else was pushed in between.
set -euo pipefail
git config user.name "site-bot"; git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add data
git diff --cached --quiet && { echo "nothing changed"; exit 0; }
git commit -qm "$1"
for i in 1 2 3 4; do git pull -q --rebase && git push -q && exit 0; sleep $((i * 5)); done
echo "could not save"; exit 1
