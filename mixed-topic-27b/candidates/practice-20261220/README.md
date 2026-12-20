# Multitopic practice · 20 December 2026

**For the full selection use [complete.py and its reproduction guide](COMPLETE.md).**
That export includes this core, eight additional practice topics and the reviewed
Values and Politics labels. It has 101,438 training rows and 762 public checks.

This candidate rebuilds the [15 December training selection](../all-topics-20261215/README.md)
for a future comparison. It changes no deployed pack, model, sampler or diagnostic. In this
directory the core selection contains **100,158 training records across 21 topics**.
It adds 2,742 new training exercises and 506 separate public diagnostics in 19 families.

## Cross-bank audit

The 107,137 original multitopic training rows contain **1,005/1,200 dev-select** and
**413/413 dev-unseen** records of [worked-v2](../../../reasoning-worked-v2/README.md).
Both the pack row ID and normalized text agree. This is a property of the data.
It does not tell us which rows a checkpoint saw. Before reusing a score, intersect the
actual sampled IDs of the checkpoint and its ancestors with [the change log](changes.jsonl.gz).
A partial or missing sample history leaves exposure unresolved. Training again from an
already exposed checkpoint cannot make those questions fresh.

Of 14,000 bw1 questions about lights, 6,776 match a held-out ancestral probability graph
under [the original canonicalizer](../../../reasoning-checked-20261220/bayes.py).
5,474 of those are outside the entire worked-v2 lights bank. Direct ID checks against the
specialist bank alone therefore miss them. Another 1,204 questions use the four chance
and six finite probability families. Their checks include complementary binomial indices
for fair coins and proportional counts for equiprobable outcomes. The other 7,403
probability rows from the older reason-* generator receive the text and identity checks
only. Distinct variable names, translations and unrelated templates can still hide overlap.

Each removal gets one reason, with direct links taking precedence over calculation matches.

| Excluded from 15 December | Rows |
|---|---:|
| Worked-v2 development prompts | 1,418 |
| Training records excluded by #130 | 1,254 |
| Additional equivalent specialist calculations | 5,495 |
| Additional chance calculations matching the original multitopic check | 10 |
| Other members of excluded groups | 1,543 |
| Broken C++ duplicate-removal example | 1 |
| **Total** | **9,721** |

For lights we group by the underlying source world, dropping the train and final view
suffixes. Other rows follow the original group IDs. Some numeric groups span multiple
families and the exclusion is intentionally conservative. The probability pool falls
from 22,607 to 14,078. Report actual per-topic draws and supervised answer tokens after
repacking. Unchanged weights do not preserve exposure.

## Changes to the material

| Topic | New train | Public check | Contrast |
|---|---:|---:|---|
| Ukrainian | 214 | 42 | Numeral agreement, addressee and recipient, ambiguous pronouns |
| Concise language | 280 | 56 | Strict and inclusive limits, provisional and confirmed rooms |
| Mathematics | 408 | 72 | Curvature away from the vertex and three solution sets for linear equations |
| Physics | 408 | 72 | Rotating vectors or axes, displacement versus distance at a reversal |
| Drone navigation | 480 | 96 | Simulated calibration, axis order, duplicate versus independent observations |
| Flight simulation | 400 | 80 | Interval endpoints, missing and duplicated samples, signed Euler errors |
| C++ | 248 | 40 | Signed division, copied captures, scans, short-circuit bounds |
| Python | 192 | 32 | Floor division, closure aliasing and accumulated balances |
| Software engineering | 112 | 16 | SQL outer joins with NULL values and filters in ON or WHERE |

In 64 original room questions the last number always gave the room. Across the new
144 room prompts this works only 48 times. Reversing presentation order does not change
the confirmed room. All 176 original sensor answers were the reference height plus seven metres.
New logs can imply a shift, a scale factor, both or neither. Tests derive solutions
from the printed numbers. A test for referent editing checks the paired structure,
without claiming that there is only one acceptable Ukrainian wording.

Eight capacity exercises now use agreement such as “22 особи”. Another 65 Ukrainian
questions explicitly state that the parcel was wrapped in paper before asking for
its origin. Revisions retain the previous ID and question digest. No check prompt is edited.
The discarded C++ target cpft-4f4854d39f739e8c only added whitespace. With [7, 7] it
compares nums[2] before checking the bound. Synthetic replacements test both possible
endings, including the case where a reversed guard happens to work.

## Reproduce the core selection

Run here in a complete checkout using Python 3.12, Node.js 24 and a C++20 g++ compiler.

```sh
python3 -B -m unittest test_language test_sciences test_simulator test_programs test_selection
python3 -B selection.py /tmp/practice-core > /tmp/core-audit.json
cmp CORE.json /tmp/core-audit.json
```

The output must be new. To reuse already materialized 15 December files, pass
`--train PATH --check PATH`. Both are digest checked. Otherwise the script joins
the repository gzip parts and replays the original 1,472 public questions from source.
It additionally screens the 98 published language and spatial prompts and the 2,448
public specialist exercises. Questions use NFKC, case folding and whitespace normalization.
Every new family reserves at least one whole group, approximately one sixth by hash rank.
Related variants, languages and paired C++ and Python exercises stay together.
The generators use no private data. Original upstream rights remain subject to the
[existing review](../../provenance/RIGHTS-AND-INTAKE.md).

Only train.jsonl is training input. Use the prompt and response fields and any existing
system instruction. [Additions](additions.jsonl.gz) are already included in that output.
[Public checks](check.jsonl.gz) have answers for scoring and must stay outside training.
[CORE.json](CORE.json) lists SHA-256 over **uncompressed** output files, counts and split
coverage. The scripts verify all three compressed mirrors against regenerated bytes.
The tests run only locally authored example code. Before any run, check the new tokenizer
pack, answer masking, lengths, sampling and independent private evaluation. No trained
model improvement is established here.
