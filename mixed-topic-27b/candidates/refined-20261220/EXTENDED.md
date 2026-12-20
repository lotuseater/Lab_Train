# Extended 21-topic selection · 20 December 2026

Use this export for new comparisons. It incorporates [the reasoning revision](README.md)
and adds 1,249 training prompts and 249 separate public checks. In total there are
**103,267 training prompts and 1,651 public checks**. The builder also revises 537
training rows while preserving the number of records in each affected source.
No existing diagnostic has been rewritten or moved to training.

## Build and verify

From this directory in a full Lab_Train checkout, use Python 3.12 with SQLite,
Node.js 24 and g++ with C++20 support. Choose an unused output path.

```sh
set -eu
python3 -B -m unittest discover -v
python3 -B extend.py /tmp/edu-extended > /tmp/extended-report.json
cmp applied/EXTENDED.json /tmp/extended-report.json
```

With an existing verified **refine.py** export, pass `--source DIRECTORY`.
An optional `--check FILE` accepts the digest-checked 15 December check.jsonl.
Otherwise the command reconstructs the earlier selections. It checks the manifest
and full payload digests at each stage. [EXTENDED.json](applied/EXTENDED.json)
pins the final uncompressed files.

| Output | Use |
|---|---|
| train.jsonl | Only training input. Use any existing system instruction, then prompt and response. Exclude annotations from model text. |
| check.jsonl | Previous 1,402 public checks plus 249 new checks. Withhold responses from inference. |
| weights.json | Unchanged ordering and weights for all 21 topics. |
| selection.json | Final topic counts, current revision counts and output digests. |
| changes.jsonl | Cumulative ID history, including the [last 537 revisions](applied/edits.jsonl.gz). |
| delta-train.jsonl and delta-check.jsonl | Current additions only. Both [training](applied/delta-train.jsonl.gz) and [public](applied/delta-check.jsonl.gz) mirrors are already included in the corresponding full files. |

The two new selections together exclude 2,620 rows, revise 5,438, and add
4,449 training examples and 889 public checks relative to #134. A fresh export
preserves all 8,280 Values and 1,120 Politics records byte for byte, including
their topics and IDs. Hashes for each protected topic cover the raw JSONL lines in
their original sequence. The original source bank remains unchanged.

## Corrections

- [Ukrainian](ukrainian.py) corrects 393 answers and eight instructions. The Chinese
  numeral 一 appeared 154 times in dialogue and attribution positions across 116
  correction targets. Other fixes include hyphenation, prepositions, hidden characters,
  spacing, imperative forms and one trailing comma in an extracted answer.
  The grammar tasks keep the original learner text.
- [Physics](numerical.py) specifies signed displacement along an axis in 110 prompts.
  The worked results remain unchanged.
- [C++](development.py) replaces 17 concept answers. Examples distinguish a waiting
  deadline from cancellation, handle exception paths with a held permit, and clarify
  constness, special members, ownership and lifetime.
- [Python](python_cases.py) revises nine MBPP tasks with explicit input contracts,
  examples and fresh implementations. The old array comparison skipped the last
  element. Other cases include invalid triangles, oversized cubes, August, integer
  digit counts, short strings and case-insensitive vowel coverage.

Programming edits require an exact prompt-and-answer digest. The nine MBPP source
IDs end in 646, 650, 677, 826, 850, 866, 891, 914 and 967. The source credits
Austin et al. (2021) and records [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The upstream author field remains historical attribution. The revision author and
immediate prior ID identify these changes. See [source rights and intake](../../provenance/RIGHTS-AND-INTAKE.md)
for outstanding source verification. The new mirrors contain only newly authored exercises.

## Added practice and checks

| Topic | Train | Check | What changes within a group |
|---|---:|---:|---|
| Ukrainian | 21 | 3 | Ask for a nearby fact or an unsupported detail from the same passage. |
| Concise replies | 24 | 8 | Vary the availability of two book formats independently while both prices remain visible. |
| Mathematics | 180 | 36 | Project the same quadratic onto a line with three inner products. |
| Physics | 240 | 48 | Reconnect the same three ideal resistors in four topologies. |
| Drone navigation | 180 | 36 | Vary horizontal and vertical display scales on a virtual park map. |
| Flight simulation | 180 | 36 | Compare explicit Euler, implicit Euler and trapezoidal updates of a display offset. |
| C++ | 168 | 32 | Reverse sorted order and switch between present and absent keys in a half-open subrange. |
| Software engineering | 160 | 32 | Filter individual sales or entire shops by minimum, maximum or total quantity in SQLite. |
| Python | 96 | 18 | Reverse zip argument order or exhaust both iterators with zip_longest. |

The 224 groups keep translations and variants on one side of the split. The
[tests](test_extend.py) check membership and output accounting. Numerical controls
use residual orthogonality, independent circuit equations, forward map scaling
and the defining step equations. Programming tests run newly authored snippets
with C++20, Python and SQLite. No legacy corpus program is executed.

The public checks share templates with training. The new Ukrainian reading and
stock families each reserve only one group. Interpret them as regression checks.
Packing, context lengths, masks, sampled exposure, private overlap and model
performance still need separate verification.
