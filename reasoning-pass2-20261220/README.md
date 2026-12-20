# Reasoning, second pass · 20 December 2026

Use this candidate **instead of** the supplement from [#130](../reasoning-checked-20261220/README.md).
The checked specialist selection (33,442 training records) remains separate and unchanged.
Mix by whole groups and compare at equal supervised token budgets. Do not append the two versions
of the supplement. They share training records, and the old version would reintroduce overlaps.

| Exercise | Train | Public dev |
|---|---:|---:|
| Switches and deleted rules | 976 | 384 |
| Three-way entailment | 576 | 144 |
| Drawing from one of two boxes | 4,320 | 960 |
| Copying and selective recording | 1,536 | 768 |
| Ordering under constraints | 768 | 192 |
| **Total** | **8,176** | **2,448** |

Each language accounts for half the rows. The first four development sets retain the
original 2,256 records. Report the new 192 public questions separately. All are public
diagnostics and have influenced data design. None is a fresh confirmation set.

## What changed

**Boxes.** Holding out the box size separated the two individual likelihoods as a pair,
yet 336 of 480 public posterior questions used a training prior and likelihood ratio.
For example, two red draws without replacement from boxes with 2 and 6 red beads out
of 10 give the same ratio (1/15) as two blue draws from boxes with 6 and 2 red out
of 8. With the same prior these have the same posterior despite different probabilities
of seeing those draws. This is a shared calculation, independent of model behavior.

The replacement uses sizes 11–18, mirrors the box order within each of 135 groups and
preserves 972 decreases, 216 unchanged updates and 972 increases. Among the 480 old
public posterior questions there are now zero repeated updates and zero repeated
posterior values even allowing box swaps. Excluding repeated numeric answers is
deliberately conservative. This changes the distribution of sizes and priors and
does not imply that the predictive questions use disjoint individual factors.

**Switches.** Two redundant edges on public graphs can be proved from surviving
two-edge chains. After removing those edges, 88 of 384 public questions repeat both
signed paths, initial bit and cut from training. Allowing global bit inversion raises
this to 176. Exclude 22 whole training groups, ignoring initial bit and cut for
the exclusion. No shared pair remains under this key. One residual shortcut matters.
The second endpoint of the deleted rule reaches the target in exactly two directed
steps precisely when either target bit becomes possible on all 384 public examples.
That shortcut decides ambiguity only. Require the actual bits and proof as well.

**Orders.** Within each group only the slot of one job changes. The answer cycles
through always, sometimes, never and impossible. An empty set of valid schedules
makes the conditional probability undefined. Answers give all valid orders with
their exact fractions, or exhibit a subset of jobs with too few slots. Training uses
five and six jobs. Development uses seven. Tests enumerate permutations separately
from the generator and verify the impossibility certificates in both languages.

## Reproduce

Run here in a checkout with Python 3.12. The builder authenticates and replays
the prior release, checks for normalized duplicate prompts against the original,
checked and prior supplemental rows, checks whole groups, and verifies [REPORT.json](REPORT.json)
and both gzip mirrors before publishing into a new directory.

```sh
python3 -B -m unittest discover -v
python3 -B assemble.py --out /tmp/reasoning-pass2 > /tmp/reasoning-report.json
cmp REPORT.json /tmp/reasoning-report.json
```

The [training rows](train_candidate.jsonl.gz) and [new public rows](orders_public_dev.jsonl.gz)
include audit metadata. Their hashes in the report are over uncompressed JSONL.
Use the generated bank/ directory for the Lab row reader. Only prompt and answer are
model text. Hide answers during evaluation. Inherited synthetic rows retain their
original writer, source and bank. New rows are Lab-generated using the local programs
and #130's bilingual renderer. No upstream license or training pin changes.

Check actual tokenizer lengths and masks before using the data. Audit prior checkpoint
exposure separately. This release does not erase previous exposure, validate blind
overlap, change a sampler or demonstrate a model gain.
