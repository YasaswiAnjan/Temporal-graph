#!/bin/bash
set -euo pipefail
cd /Users/anjan/Desktop/sdp
export S2_API_KEY="$(/opt/anaconda3/bin/python3 -c 'from pathlib import Path; print(Path.home().joinpath(".config/semantic-scholar/api_key").read_text().strip())')"
export COMP6_OUTPUT_DIR=/Users/anjan/Desktop/sdp/.planning/2026-11-27-component6-citations/staging
mkdir -p "$COMP6_OUTPUT_DIR"
sleep 120  # let the shared rate-limit window recover after the previous run
echo "=== C6 citation fetch START $(date) ==="
/opt/anaconda3/bin/python3 component6/01_fetch_citations.py --force --max-requests 0
echo "=== C6 citation fetch DONE $(date) ==="
