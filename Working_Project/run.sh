#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/backend"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
[ -f .venv/ready ] || { pip install -r requirements.txt && touch .venv/ready; }
echo "Open http://127.0.0.1:8000 (the first start takes about a minute)"
python -m uvicorn app.main:app --port 8000
