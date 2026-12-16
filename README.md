# Lab_Train — Learning Lab training data

Version-controlled training data for the Learning Lab 27B (NewHope Qwen3.8-27B). This repository
holds the data that until now lived only in the Lab's MinIO store and on the pods, so nothing
depends on a single pod.

## reasoning-worked-v2 — worked reasoning solutions for the specialist (16 Dec 2026)

34,696 training rows and 1,613 held-out rows. See `reasoning-worked-v2/README.md`.

## mixed-topic-27b — the multitopic education pack (pack-1210, 10 Dec 2026)

The owner-topic education corpus for the 27B, across five topics:
**ukrainian, values, politics, cpp-software, logic-probability-reasoning**.

Authoritative counts (from `mixed-topic-27b/provenance/acquisition/manifest.json`):

| Measure | Value |
|---|---|
| Distinct questions | **274,300** (floor 100,000, met) |
| Packed records | 455,999 |
| Exact-duplicate records removed | 116,065 |
| Eval-excluded records | 4,185 |
| Non-question records | 61,309 |
| Retained training tokens (prompt+system+response) | 80,453,336 |
| Retained JSONL (pre-pack) | ~405 MB |

Provenance object in MinIO:
`myminio/zlydni/gorobchyk/learning-lab/mixed-topic-27b/pack-1210/assembly-20261210T144211Z/train.jsonl`
(sha256 recorded in the assembly manifest).

### Layout

- `mixed-topic-27b/data/pack-1210/` — the actual training data, mirrored from the MinIO
  `pack-1210` prefix. Large `.jsonl` files are **gzipped** (`.jsonl.gz`) so each stays under
  GitHub's 100 MB per-file limit; this repo uses plain git, not Git LFS. Decompress with
  `gunzip -k file.jsonl.gz`. The key files:
  - `assembly-20261210T144211Z/train.jsonl(.gz)` — the recipe's declared ft-format pack.
  - `train-0654014ad3ab/train.jsonl(.gz)` and `packed-27b.tar.zst` — the packed training input.
  - `curriculum-2a086eb9b576/curriculum-train-delta.jsonl(.gz)` — the full curriculum corpus.
  - `training-pack/acceptance/…` — acceptance populations and sampling order (already `.gz`).
- `mixed-topic-27b/provenance/` — manifests, recipe and reports that define and verify the data
  (`recipe.json`, `acquisition/manifest.json`, `assembly/manifest.json`, `REPORT.md`,
  `ACQUISITION.md`, `answer-audit.json`, tokenizer log, SHA256SUMS).

### Verifying

Each MinIO object's sha256 is in the provenance SHA256SUMS / manifests. After `gunzip`, the
uncompressed file's sha256 matches the recorded value. The recipe's `pack` sha256 is
`b80406d1dc3aed42012fe80bbe064e039a30f3defa79e301b287a764243635a1`.

### Notes

- The ft-format is chat-input JSONL, packed to 8,192-token rows, tokenized with the recorded
  tokenizer (config sha in the manifest).
- This is the data only. Model weights, checkpoints and run receipts stay in the Lab repo and
  MinIO; they are intentionally not copied here.
