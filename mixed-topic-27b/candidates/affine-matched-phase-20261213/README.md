# Conditional probability: matched-slope, opposite-rounding-phase TRAIN candidates

**NOT ADMITTED.** This is an original, deterministic synthetic dataset to support future Learning Lab reasoning experiments. It is not an independent evaluation panel, a trained-model result, or a selected 27B pack. The original Reason2B, S5, FAN, Memory200 and archived affine results are untouched.

## Why this candidate exists

The earlier [affine text-to-structure training candidate](../affine-text-to-structure-20261213/README.md) contained 96 linked groups intended to test whether changing the starting probability changes the final rounded answer. Its [rounding audit](../affine-text-to-structure-20261213/ROUNDING-CONTRAST.md) found a serious shortcut: **91/96** groups' binary change/no-change labels can be guessed using only the net probability displacement. That heuristic need not compute either answer.

For a chain of conditional transitions,
`p_next = h*p + l*(1-p)`,
the exact composed map is `F(p) = A*p+B`. Changing `p0` between two values causes the same displacement `|A|*|Δp0|` whenever `A` and the two starts are fixed. Yet the rounded answers can differ or remain equal depending on **B**, the phase relative to a two-decimal rounding boundary.

This candidate deliberately constructs **two chains with identical signed A, initial p0 values, length and sub-cent displacement, but with different B and opposite change/no-change labels**. Merely inspecting slope or displacement no longer distinguishes them.

### One exact matched example

Both three-step chains below start at `p0=0.8` or `p0=0.9`, and have the same signed slope `A=-0.048`; their final probabilities differ by the same `0.0048`.

| Chain | Step 1 (h,l) | Step 2 | Step 3 | Round F(0.8) | Round F(0.9) | Changed? |
| --- | --- | --- | --- | ---: | ---: | --- |
| First | (0.5,0.1) | (0.7,0.3) | (0.7,1.0) | 0.86 | 0.85 | Yes |
| Second | (0.4,0.0) | (0.7,0.3) | (0.7,1.0) | 0.87 | 0.87 | No |

Both h-l values at step 1 equal `0.4`, and all other step slopes are unchanged. The shift modifies the intercept but not the derivative. Answers are from **exact integer rational arithmetic** with half-up rounding, not floating-point approximations.

## Actual source dataset

There are **64 matched sets × 8 training rows = 512 records** in `train.jsonl`.

Each matched set contains two transition chains × two starting states × two translations (English/Ukrainian). The 8 rows are one indivisible semantic unit for future train/dev/test splitting.

| Dimension | Values |
| --- | --- |
| Chain depth | 32 sets with 3 links; 32 sets with 5 links |
| Rounded-change class | 64 changed chains; 64 invariant chains |
| Index and language balance | First chain changed in 32/64 sets; EN 256 rows, UK 256 rows |
| Exact signed slope+starts tuples | 64 distinct tuples, shared only within each matched set |
| Probability displacement per start change | 0.002268 to 0.0096; always strictly below 0.01 |
| Numeric problems and translation pairs | 256 unique numeric prompt cases; each appears in EN and UK |
| Source | Completely original synthetic generated data, seed 16,404,755 (`0x0fa5113`) |
| Proposed trainer input | Only `prompt` and `worked_response`, after validation and pack approval |
| Actual training admission | **None** |

The `group`, `chain`, `start_variant`, `parameters` and `answer` fields are audit/provenance metadata. They are NOT independent evaluation labels and must not be concatenated into a model's prompt. No `changed/same` role label is present in the training records. The generator balances which chain has the changed result, so chain index alone is also uninformative.

## Source verification and baseline

`generate.cjs` deterministically emits the exact JSONL. `verify.cjs` parses the **VISIBLE PROMPT** and independently composes affine coefficients with BigInt, checks all exact fractions and two-decimal half-up answers, verifies bilingual identity and all 64 pair constraints, and refuses unexpected role-label fields. The generator is not its own verifier.

`test_verify.cjs` includes successful-source checks and deliberate corruptions, including an entire individually-valid chain swapped into an incompatible matched group: each row's arithmetic remains correct, but the **joint slope-matching** test must refuse it. `METRICS.json` records fixed-source counts, blob identities, and evidence limits.

**Observed isolated JavaScript source checks:** 512/512 exact answers and intermediate traces, 64/64 matched sets, 25/25 regression assertions, and byte-identical regenerated JSONL. This was run with exact GitHub source code in a bounded V8 environment, **not** as a full Node CI suite, native model or training job.

For a normal Node checkout, reproduce using:

```bash
cd mixed-topic-27b/candidates/affine-matched-phase-20261213
node generate.cjs | cmp - train.jsonl
node verify.cjs
node test_verify.cjs
```

### Stronger shortcut control, not evidence of model success

Each of 64 pairs contains one chain whose start change alters its two-decimal answer and another whose answer stays the same. The exact signed `A` and both starting probabilities are identical within the pair. Therefore any deterministic rule that sees **only these shared attributes** must give the same prediction for both and score exactly **64/128**. The older one-cent displacement threshold also predicts "unchanged" for every new chain, yielding **64/128 (50%)**.

A further cheap within-pair heuristic guesses that the chain with the **larger h at the shifted edge** is the changed-answer one. It gets **31/64 matched pairs** (the opposite guess gets 33/64), again using TRAIN examples only. This is one additional shortcut screen, not an exhaustive proof that the candidate has no other spurious cues.

The old **91/96** and new **64/128** results are on deliberately different synthetic TRAIN populations. Their difference does **not** show better model capability or estimate natural task frequencies. Even this stronger set may contain other template or answer-position cues.

The current exact numeric tuple overlap with the older affine candidate is **0 of 256 new versus 192 old numeric cases**, after each source's own validation. This does not screen paraphrases, protected evaluation items, or other selected packs.

## Honest scientific and data-admission limits

The 64 sets are **purposefully conditioned** on a rare sub-cent phenomenon, then selected by their rounded outcome. Do not describe their changed/no-change counts as ordinary real-world probabilities. EN and UK versions are semantic aliases; splitting them across training and evaluation gives memorization a free advantage. All eight records and near-paraphrases belong together in one partition.

The existing Exp/data steward must perform original-source rights checks, exact and semantic overlap screening across **previous packs and sealed/private evaluations**, group-disjoint partitions, tokenizer/target-mask verification, and answer/translation review before a separate selected training pack can be assembled. None of those is implied by the checks above. Other experiments' identities and scientific preregistrations remain unchanged.

A useful future comparison, if independently qualified, is: host-only answer; learned text→`(p0,h,l,confidence)` extraction with exact composer; matched learned recurrent combiner; and a gold-extraction upper bound. Score **both numeric answers correct per chain**, correct changed/invariant relation per matched pair, results on newly authored templates/laws and source-disjoint groups, factual and ethics retention, input/output tokens, latency and GPU-hours. A cheap small-model proof should precede 27B spending. Do not use these training candidates as the independent test set.

**Decision:** Retain this reversible candidate because it fixes a specific *test-design shortcut* identified in the older data. Do not adopt it into training merely because its arithmetic is correct; select it only if independent leakage and cost-benefit checks justify it.
