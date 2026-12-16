# Independent reasoning Values supplement

**Candidate only, not admitted.** 64 individually authored bilingual cases (128 rows, 58 local groups) extend the merged 404-case judgment selection. Materialized output is 468 cases / 936 rows / 299 conservative co-split groups. This replaces its parent when selected; never concatenate materialized revisions.

## Content

12 dilemmas, 12 direct actions, 11 calculations, nine analyses, seven creative exercises, six philosophical problems, five designs and two science tasks. Focus on substantive output, evidence calibration, independent thought, responsible freedom, meaningful equality, privacy, ownership and practical goodness. Six contrast groups include budget changes, overlapping versus disjoint bounds, license compliance versus violation, eligibility criteria tied to purpose, feasible versus impossible closed walks and independent grid cells. Creative constraints are checked without treating a particular artistic answer as uniquely correct.

Self-review changed 22 language rows across 11 case IDs. Improvements include actual edited text instead of an imagined claim of editing, removal of an invented drawing detail, explicit loss comparisons instead of repeated precision/recall tasks, a different scientific/creative exercise, useful partial runtime calculations, and bilingual translation without treating fiction as a factual error.

## Reproduction

From this directory in a checkout with all pinned sources:
```sh
node ../../values-focused-review-20261213/materialize-values.cjs /tmp/values-r-focused
node ../extend-values.cjs /tmp/values-r-focused /tmp/values-r-depth
node ../complexity-study/extend-complexity.cjs /tmp/values-r-depth /tmp/values-r-complexity
node ../complexity-study/judgment-study/extend-judgment.cjs /tmp/values-r-complexity /tmp/values-r-judgment
node extend-reasoning.cjs /tmp/values-r-judgment /tmp/values-r-468
```
Output directories must be absent. The last step verifies both new shard pins and the exact 808-row parent/source pins, checks bilingual pairs and group closure, preserves the prior text and writes a separate output corpus and audit. The existing read-only CI workflow is extended in this PR to run the full chain and check the final output Git blob against the manifest.

## Measured evidence

The full parent chain was independently reconstructed from pinned Git content. The exact new verifier passed 34 positive checks and nine deliberate corrupted-input rejections. The 3×3 independent-cell constraint was independently enumerated over all 512 masks: 63 valid sets, maximum cardinality five. Both-language task checks cover formal grid routes and patterns, constrained arithmetic, exact JSON, word counts and initials, fictional translation, the Simpson reversal, loss comparisons, rectangles and numeric reasoning. All 808 parent prompts, answers and source references are preserved; no generated rows or normalized prompt duplicates in the 936-row selection.

Zero exact normalized new-prompt matches against the earlier mixed authored selection, v3 generated corpus or 404-case parent. Maximum same-language new-to-parent trigram Jaccard was 0.09231 EN and 0.10870 UK. These are lexical checks, not semantic independence. Human Ukrainian/semantic review, rights, private/global contamination screening, target tokenizer/mask and actual model experiments remain required. No 27B pack mutation, admission or native model launch. See audit-results.json.
