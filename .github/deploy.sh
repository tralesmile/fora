#!/usr/bin/env bash
# Tests first: a broken site never replaces a working one.
set -euo pipefail
python -m unittest discover -s tests -q
python build.py
if [ -z "${CLOUDFLARE_API_TOKEN:-}" ]; then echo "Built and tested. Add the Cloudflare secrets to put it online."; exit 0; fi
npx --yes wrangler@4 deploy
