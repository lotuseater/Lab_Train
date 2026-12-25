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
