# Full 21-topic candidate · 20 December 2026

The recommended export for a future comparison has **101,438 distinct training prompts**
and **762 new public checks**. It includes the [core review](README.md), 1,280 more
training prompts, 256 more diagnostics and 104 corrected topic labels. Do not stack
these versions or mix a diagnostic file into training.

## Build and verify

From this directory in a full Lab_Train checkout, use Python 3.12 and Node.js 24.
The programming tests also use g++ with C++20 support and Python's SQLite module.

```sh
set -eu
python3 -B -m unittest discover -v
python3 -B complete.py /tmp/edu-1220 > /tmp/edu-1220-report.json
cmp COMPLETE.json /tmp/edu-1220-report.json
```

Use a fresh destination. To reuse an existing core build and the original 15 December
check file, supply `--core DIRECTORY --check OLD_CHECK_JSONL`. All core payloads and
the old check file are digest checked. The command without these flags rebuilds the
inputs. It first checks the original training and diagnostic identities, applies
the specialist exclusions and core edits, and then verifies the final files against
[COMPLETE.json](COMPLETE.json). Each digest in its sha256 table covers the uncompressed file.

| File in the generated directory | Use |
|---|---|
| train.jsonl | Only training input. Supply prompt and response and any existing system instruction. Keep labels and audit metadata outside model text. |
| check.jsonl | 762 public diagnostics with answers. Withhold answers for inference. Historical checks remain separate. |
| weights.json | Original 21 topic weights. Recalculate actual exposure before scheduling. |
| changes.jsonl | Exclusions, text revisions and topic corrections, linked to the original IDs. |
| extra-train.jsonl and extra-check.jsonl | Subsets already in the two full files. Compressed mirrors are [here](extra-train.jsonl.gz) and [here](extra-check.jsonl.gz). |
| selection.json | Release counts and digests. |

## Accounting

Starting from 107,137 records, the core removes 9,721. Among the retained records,
73 have revised text. The two batches add 4,022 training records, 2,078 Ukrainian
and 1,944 English. The final count is 101,438. Every new family has disjoint
training and public groups. Hashes for the original specialist comparisons, the
earlier package and the new files refer to different populations.

| Added in the final batch | Train | Check | What must be read |
|---|---:|---:|---|
| Analysis | 160 | 32 | Both numerators and denominators, including missing denominators |
| Machine learning | 160 | 32 | Whether examples or whole tasks have equal weight |
| Planning | 200 | 40 | Both time windows, including exact fits and no fit |
| Recall | 160 | 32 | Latest signed revision for the requested collection |
| English evidence | 80 | 16 | Whether that revision supports, contradicts or leaves a claim unresolved |
| Tool use | 160 | 32 | Which mock arguments were omitted, updated or cleared |
| Practical PC | 160 | 32 | Case-sensitive link resolution and absolute or relative spreadsheet references |
| Spatial reasoning | 200 | 40 | Clipping and edge versus corner connectivity after a grid shift |

In 111 previous workshop comparisons the smaller defect count always gave the
higher rate. Here, the same pair of counts permits either winner, a tie or insufficient
information. Across 48 paired model tables, switching the weighting rule reverses
24 winners and changes 16 tie outcomes. The two scoring rules agree on the other eight.
For the grids, opposite shifts preserve visible area while changing component sizes.
Tests recompute results with inverse mappings and an independent connectivity algorithm.
The mock tool cases use one room-search schema. No system command or external service
is executed by those examples.

## Values and Politics

The former topic heuristic matched “Ukrainian” in translation requests and “vote” in
family and creative-writing cases. The reviewed [case list](complete.py) moves 13
cases to Values for sampling. Four wordings in each language move together. All
104 rows keep their IDs, prompt and response text, attribution and original group.
No cases are added or removed from the underlying Values source. This is an editorial
choice for the selected mix, not a general classifier. Values now has 8,280 training
rows and Politics has 1,120. The original development labels remain unchanged.

## Evidence limits

The old mix contains 1,418 evaluation prompts from worked-v2. Filtering the new file
cannot undo prior training. Check actual sampled IDs and ancestor checkpoints before
claiming any result is fresh. See the [core audit](README.md#cross-bank-audit) for
coverage limits, especially older probability templates. The public controls share
templates and have been used during development. The final diagnostics cover 17 topics.
Keep separate checks for probability, logic, Values and Politics. The new selection
has passed data tests and input reading only. Packing, tokenizer lengths, answer masks,
supervised-token allocation, blind-set overlap and trained model performance need new
evidence. Source rights and historical attribution remain as in the core review.
