#!/bin/bash
set -euo pipefail
python3 generate.py
python3 vary.py
python3 confirm.py
python3 check.py
for split in train varied dev long confirm; do
  gzip -n -9 -c "$split.jsonl" > "$split.jsonl.gz"
done
sha256sum -c SHA256SUMS
