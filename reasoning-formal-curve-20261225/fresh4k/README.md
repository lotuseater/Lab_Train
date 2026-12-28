# `fresh4k`: formal-v1 with 4,096 fresh held worlds as `held_all` (28 December 2026)

A bank folder for the Lab's stage C catalog (bank `formal-v1-fresh4k`), so that a system trained on `formal-v1`
can be read at fixed weights on the attention scale screen of
[`evaluation-attention-formal-20261228`](../../evaluation-attention-formal-20261228/README.md) (pull request 284).
Nothing here is new data: every file is a byte-identical copy of a file already in this repository.

| File | Rows | SHA-256 | Copy of |
| --- | ---: | --- | --- |
| `train.jsonl.gz` | 20,000 | `32b2b02ac73efeb907ca314ad4414f10b9e7dc149e12d9c54a8da9b76588895b` | `reasoning-formal-20261222/data/train.jsonl.gz` |
| `dev.jsonl.gz` | 256 | `7d949fc982c376bce21f93ec66932ab0099cb958bcd2a779a9b59c3954dde1c5` | `reasoning-formal-20261222/data/dev.jsonl.gz` |
| `words.jsonl.gz` | 256 | `41b247eb84e7effebfce1989230b0027671fc0426c2b2e66ceccbe4324911c6d` | `reasoning-formal-20261222/data/words.jsonl.gz` |
| `long.jsonl.gz` | 256 | `bb402a73638c30b86cdb0ea3278a9c67376c89521ec8e83a4865395a7a586846` | `reasoning-formal-20261222/data/long.jsonl.gz` |
| `held_all.jsonl.gz` | 4,096 | `b0957d1c5da78db02c8f7b1644d21d1d91d4e065ad42380c33e48185de4b4da0` | `evaluation-attention-formal-20261228/data/held_all.jsonl.gz` |

Why a folder of copies: the Lab's catalog pins one folder a bank, and its driver gives a run a private copy of the
pinned files of that folder. The held file's owner is the data agent; its description, its cells (logic, looking
ahead, counts; short and long) and its checks are in its own folder and are not repeated here. If that file is ever
rebuilt, this copy is replaced in the same change and the catalog's pin with it.

How it is read: only by rows that train nothing (a compare of a trained run with `held_all`), in the file's own
fixed order, the same file for every arm. No run trains on `held_all`; `train` is here only because the catalog
asks every bank for it.

Assembled by `agent:gluetrain` with `git show` of the five source paths at this repository's main and checked with
`sha256sum` against the digests above.
