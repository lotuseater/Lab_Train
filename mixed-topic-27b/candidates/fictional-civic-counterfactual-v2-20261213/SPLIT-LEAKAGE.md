# Split-leakage diagnostic for the fictional civic v2 training candidate

This is an additive, read-only audit of the **public, unadmitted** candidate, not a model experiment.
The candidate JSONL remains unchanged: Git blob `82a013a56d118676e2faa3f8ad1211533cb30b85`,
recorded SHA-256 `926061d231d88f2ed33321e8756931c5decc33ecd57aa24ce1df72d99014cc08`.
The original source is 1,536 rows: 48 groups, eight numerical variants per group, four renderings per numerical variant.

## What was measured

A deliberately weak lookup stores numerical signatures from the training portion of each fold. Its key contains
only the three weights and the numerical A/B fields parsed from the prompt, excluding language, poster disclosure
and the answer metadata. When a signature has not been seen, the fallback predicts the majority label for its
missing-field pattern, fitted only on the fold's training portion. This fallback is also reported by itself.
The separate oracle enumerates every possible missing integer in the stated domain and verifies the recorded label;
the lookup predictor does not use that oracle at prediction time.

Use five folds. Sort unique split units, shuffle using the fixed xorshift seed `0x6e91c4b7`, then allocate
round-robin. Compare row ID units with entire semantic group ID units. Reversing input file order leaves the
result unchanged.

| Diagnostic | Row split | Group-disjoint split |
|---|---:|---:|
| Evaluation rows (sum over folds) | 1,536 | 1,536 |
| Rows with a numerical signature seen in training | 1,532 | 0 |
| Rows belonging to a group seen in training | 1,536 | 0 |
| Lookup + fallback correct | 1,536 (100%) | 768 (50%) |
| Missing-pattern-only correct | 768 (50%) | 768 (50%) |

The earlier exploratory assignment reported in Lab issue 132 comment 7665296205 yielded 99.21875% row
accuracy with 1,512 signature hits, and the same 50% grouped accuracy. These are different fold assignments;
neither result is a claim about all random splits. The fixed, reproducible assignment above is the one used
by the committed test.

The exact numerical signature inventory has 384 keys; every key has four renderings, one group, one variant
and one label. A row split is therefore not a meaningful generalization benchmark even if exact prompt
strings are distinct. Group separation prevents this particular leakage, but does not prove semantic novelty
with respect to other candidates, prior training packs, public sources, or unseen private tests.

## Reproduce

From the repository root, with Node.js:

~~~sh
node tools/tests/test_civic_split_leakage.cjs
node tools/audit_civic_split_leakage.cjs mixed-topic-27b/candidates/fictional-civic-counterfactual-v2-20261213/train-candidates.jsonl
~~~

Source: `tools/audit_civic_split_leakage.cjs`, blob `3be7a48ccfff10fe6a267a2b8552e16bc0002444`.
Test: `tools/tests/test_civic_split_leakage.cjs`, blob `1b529f7383623f98962e04916a212e9315437fda`.
The pure audit/test functions were executed against the exact GitHub text of the pinned JSONL in an isolated
V8 runtime: 16 assertions passed, including eight targeted negative cases and deterministic input-order reversal.
The measured local computation was 62 ms for this test invocation, excluding source fetch and file I/O.
The standalone Node CLI wrapper, checkout SHA-256 check and native Lab runtime were not independently run
in this audit. No new model training, GPU job, actual selected split, or content-rights determination occurred.

## Intake consequence

Keep all translations, nuisance changes and numerical variants of a semantic group together. When joining
multiple candidate sources, additionally union overlapping groups by exact signatures and independently
review semantic overlap, including with v1. For a later private held-out evaluation, use new groups and
changed templates/number ranges. Report group-weighted results and per-language/per-class results, not only
row-level averages. Keep the metadata out of model inputs, preserve the original candidate's immutable
identity and let the existing Exp owner determine actual selection, rights, target mask and admission.
This diagnostic is a reusable check, not an extra approval step.
