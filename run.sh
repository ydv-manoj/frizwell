#!/usr/bin/env bash
# One command: sets up the venv on first run, then asks a question (or --all for the 10 brief questions).
#   ./run.sh "What was UK CAC in September 2026?"
#   ./run.sh --all
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
exec .venv/bin/python ask.py "$@"
