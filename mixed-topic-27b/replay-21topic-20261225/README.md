# General replay for Combined V1 (25 December 2026)

`train.jsonl.gz`: 96,507 prompt and response rows in Ukrainian and English over 19 topics, for the part of a training run that keeps a model's general
abilities. It is the reviewed 21-topic selection (`../candidates/refined-20261220`, `train.jsonl` sha256 cf9ee29f...) without its topics `values` and
`politics`, which a run doses in a stream of their own. The order is the selection's. No text was written for it: every row is what `reviewed.py` rebuilds
from the files that are already in this repository.

- Fields: `id`, `group_id`, `topic`, `language`, `prompt`, `response`.
- `id` is unique. No row shares a prompt or a group with the selection's 2,179 checks.
- `manifest.json`: rows by topic and language, digests of the file and of what it comes from.

To rebuild: `python3 -B reviewed.py DIR` in `../candidates/refined-20261220`, then `results/literature/curriculum/replay_subset.py DIR/train.jsonl OUT` of the
lab repository. Both digests were reproduced on 25 December.

## Rows near the compares (review, board 2465 and 2474)

`replay-21topic-near-compares.jsonl`: 720 `{"id": ...}` lines, the layout `--replay-exclude` reads: every row of the 304 groups that hold one of
the 419 rows near a row the compares read (`general_text_lab_train`, `eval_panel_v1` of the lab repository's fixtures). A row is near when it
shares 10 or more 13-word runs of normalised text with one compare row, runs found in 20 or more rows of this file being template. The compare
rows themselves are left out by their own ids. `replay-21topic-near-compares.manifest.json` holds the counts, the rule and the digests of this
file and of both compares; `python3 -B near_compares.py FIXTURES_DIR` in this folder rebuilds it. A topics21 arm leaves these rows out.

**v2 (Hope 2528, literature 2541), use this one.** v1 dropped as template every run found in 20 or more rows of this set, so a passage copied
20 or more times, and the shared instructions of several panel families, were not counted. `replay-21topic-near-compares-v2.jsonl` lists 6,956
rows of 5,071 groups: a row is near when its normalised prompt (or prompt and response) equals a compare row's, or when it shares 10 or more
13-word runs with one compare row, leaving out only the compares' own template (runs found in 3 or more compare rows). Nothing is dropped for
being common in this set. `python3 -B near_compares_v2.py FIXTURES_DIR` rebuilds it; `--selftest` checks that 19, 20 and 21 copies of a shared
passage are all near. No threshold separates copies from rows of the same generator, so the list is not a certificate of no overlap: a clean
reading of the eval panel uses the families with no twin in this set.
