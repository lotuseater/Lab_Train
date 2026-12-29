# Formal longer bank for the Values comparison

This is the half-long mixture requested in BOARD 10765 for the
prewritten comparison in Lab #5426. The source is
`reasoning-formal-20261222`. Both the existing generators and the
existing wordings are pinned by digest. No new sentences or formal
kinds were introduced. New rows are fresh draws from those sources.

| Subject | Long training rows | Training statement counts | Held longer counts |
| --- | ---: | ---: | ---: |
| Counting | 3,333 | 12–16 | 17–22 |
| Forward chance | 3,333 | 9 or 11 | 13 or 15 |
| Logic | 3,334 | 11–17 | 18–22 |

The mixed train file contains 10,000 retained short rows and 10,000
long draws. Per-subject row totals equal the original 20,000-row
bank. Dev, words, long and shown are byte-identical copies.
`longer.jsonl.gz` contains 256 independent questions in the original
formal wire format. Its matching input-only file contains no keys.

All 10,256 fresh examples pass the pinned C++23 formal engine and B2
pointer checks. The maximum full training chat length is 269 tokens
and the maximum longer chat length is 399 with 64 reply tokens
reserved. The original prompt inventory and both new partitions have
no exact prompt collisions. The experiment in #5426 evaluates this
data with its own fixed runtime round schedules. Row count is
matched, while sequence length varies.

```sh
python -B build.py --lab /path/to/pinned/Learning-Lab --out /tmp/formal-longer
FORMAL_LONGER_LAB=/path/to/pinned/Learning-Lab python -B -m unittest -v
python -B qualify.py --tokenizer /path/to/tokenizer.json --template /path/to/chat-template
```

The pinned Lab tree can be identified by the three generator
digests in the manifest. Pipe the native fixtures from
`qualify.py` into the existing w72-tollens C++23 verifier.
No model or training run was launched for this release.

[Manifest and file digests](data/MANIFEST.json) · [Native qualification](data/QUALIFICATION.json)
