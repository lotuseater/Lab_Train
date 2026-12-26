# pack-1210 train-0654014ad3ab: notes

## Rows near the compares (review, board 3624 and 3650)

`pack-1210-near-compares.jsonl`: 11,282 `{"id": ...}` lines, the layout `--replay-exclude` reads, of rows of `train.jsonl.gz`
near a row the compares read (`general_text_lab_train`, `eval_panel_v1` of the lab repository's fixtures): the same normalised
prompt (or prompt and response), or 10 or more shared 13-word runs with one compare row, leaving out only runs found in 3 or
more compare rows (the rule of `replay-21topic-20261225/near_compares_v2.py`). This pack has no `group_id`, so each row is its
own group. All come from `general_text_lab_train`; by topic: logic-probability-reasoning 8,957 of 50,144, cpp-software 2,280 of
10,290, ukrainian 41 of 41,359, values 4 of 228. `pack-1210-near-compares.manifest.json` pins this pack and both compares;
`python3 -B near_compares_mix4.py FIXTURES_DIR` here rebuilds it, `--selftest` checks the rule. A heuristic, not a proof of no
overlap (Hope 2528). Why: 48 of the 128 `general_text_lab_train` pieces shared 10 or more runs with a row a stage 3 run drew
from this pack (every 25th row), and their answer loss fell 2.18 nat against 0.63 for the rest (board 3624).
