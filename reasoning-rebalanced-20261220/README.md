# Specialist selection with joint evidence · 20 December 2026

For new comparisons, use this bank in place of [the checked bank](../reasoning-checked-20261220/README.md)
from #130. The [separate supplement](../reasoning-pass2-20261220/README.md) from #132
can still be used with it. Combining old and new versions of the same bank would restore
the exclusions. This selection is separate from the 21-topic export.

| Population | Rows | Use |
|---|---:|---|
| Training | 34,414 | 33,442 original checked rows minus 180 exclusions plus 1,152 new rows |
| dev-select | 1,200 | Unchanged records and ordering |
| dev-unseen | 413 | Unchanged records and ordering |
| [New public checks](public.jsonl.gz) | 288 | Separate from the bank and from both original scores |

## What changed

A consistent swap of the two states of a light can leave the inference task
unchanged up to complementation. It swaps the corresponding input axis in
each child, complements the light's own rates and flips any reported evidence
for it. The earlier comparison already allowed renaming and ignored irrelevant
descendants. The [additional screen](rebalance.py) extends that comparison to state
swaps using the [same transformation](../mixed-topic-27b/candidates/refined-20261220/lamp_review.py)
as the multitopic filter.

Of 1,252 training questions by the lights writer, 179 match a development
calculation under that test. Exclude those and one more member of the 178
affected clusters. The 68 held-out keys expand to 479 representations.
A separate implementation reduces them to 63 equivalence classes and checks
that none is shared with the retained lights training questions. This is a
restricted graph comparison. It does not detect every algebraic equivalence.

The 104 remaining questions from the deduction subgroup all round to an
endpoint, 58 to zero and 46 to eight. [The new exercises](evidence.py) use
a three-bit simulator. Six variants share a prior, first observation, query
and observed bits. Changing thresholds for the last bit gives an interior
increase, an interior decrease, an unchanged probability, exact zero, exact
one or impossible evidence. Work includes both counts, comparison with the
prior and half-up rounding where defined. A zero denominator requires an
explanation. The new prior uses odd sixteenths, outside the old lights
writer's eighths. The two languages and six variants stay in one group.
There are 96 training and 24 public groups. Non-neutral interior posteriors
do not repeat across groups, even up to complementation. Exact endpoints and
neutral answers can recur. Evaluate counts and probabilities as well as digits.

There are also 2,741 training revisions. Explicit 180° turns replace an
ambiguous instruction in 169 orientation tasks. In 2,572 FLDx2 rows, edits
correct verb forms after “does not” or remove an invitation to take shortcuts.
Of those, 280 include a grammatical repair in the proof. References and
verdicts remain intact. This does not establish the semantic correctness of
each inherited natural-language inference.

## Reproduce

Run in this directory in a full checkout using Python 3.12 and a new destination.

```sh
set -eu
python3 -B -m unittest -v test_rebalance
python3 -B rebalance.py /tmp/rebalanced > /tmp/rebalanced-report.json
cmp REPORT.json /tmp/rebalanced-report.json
```

The builder authenticates worked-v2 and the parent selection, replays the
screen and checks both original development digests. [REPORT.json](REPORT.json)
covers the uncompressed payloads. The bank reader takes `/tmp/rebalanced/bank`.
The [exclusion log](excluded.jsonl.gz) and [edit log](edits.jsonl.gz) describe
only this stage. The [new training rows](additions.jsonl.gz) are already in
the bank. Public checks use prompt and answer fields with reference answers
withheld at inference. The exercises are Lab synthetic data. Existing source
and licence records remain in the bank. Changed records name their immediate
predecessor in `revised_from`.

Use the public new cases as regression checks. They share the training template.
The filter cannot remove prior model exposure. Tokenization, length limits,
supervised-token mix, private evaluation overlap and training outcomes require
separate measurement.
