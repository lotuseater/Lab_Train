#!/usr/bin/env bash
set -euo pipefail
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p "$OUT"
pack=data/train.jsonl.gz
near=data/replay-21topic-near-compares-v2.jsonl
exclude="$near"
for name in general_text_lab_train eval_panel_v1 eval_confirm_v1 eval_check_v1 eval_check_v2; do
  exclude="$exclude,$FIXTURES/$name.jsonl"
done
"$BIN"/stage_c --test-model --device cpu --bank "$PARENTS/work/bank" --seed 7451 \
  --specialist "$PARENTS/a" --specialist-result "$PARENTS/a.json" \
  --glue "$PARENTS/long-hierarchical7451" --glue-result "$PARENTS/long-hierarchical7451.json" \
  --mode all --math-bridge hierarchical --train-specialist --out-width 32 \
  --updates 2 --batch 4 --micro 4 --answer-end newline --replay-text "$pack" \
  --replay-max 98297 --replay-groups 1 --replay-rows 4 --replay-order epoch --replay-exclude "$exclude" \
  --replay-tokens 512 --left "$OUT/left" --result "$OUT/smoke.json" >"$OUT/smoke.log" 2>&1
python3 - "$OUT/smoke.json" <<'PY'
import json, sys
from pathlib import Path
from build import check, TRAIN, digest
c = json.loads(Path(sys.argv[1]).read_bytes())
r = c['replay']
check(c['status'] == 'pass' and c['updates'] == 2 and not c['nonfinite']['skipped'], 'stage C')
check(r['file_sha256'] == digest(Path('data') / TRAIN), 'wrong pack')
check((r['rows'], r['groups'], r['left_out_rows']) == (91298, 75327, 6999), 'bank coverage')
check(not r['skipped'] and r['distinct_rows_drawn'] == 8 and r['epoch_unit'] == 'group', 'draw')
print(r['file_sha256'], r['rows'], r['groups'], r['drawn'])
PY
