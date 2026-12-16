# Affine pair-contrast shortcut audit

**Public synthetic TRAIN candidate diagnostic, not model performance or admission.** Original 384 rows, 96 groups, data blob `7144c042af86347a5b77c9c43ea70cbb4eda1962`; unchanged source data. Compare a no-training pair-label shortcut with the exact rounded answer change. The computation starts from visible numeric prompts, checks them with the existing independent verifier, and uses exact BigInt arithmetic. Each bilingual group is one unit, not four independent observations.

For a composed conditional law F(p) = A p + B, the exact displacement between two starts is d = |A| |p1-p0|. With two-decimal half-up rounding, d >= 0.01 guarantees different rounded outputs. For d < 0.01, the intercept and the initial value's alignment with a rounding boundary can decide the result. The threshold-only baseline predicts changed iff d >= 0.01. It does not calculate individual numeric answers.

| Group stratum | Correct / 24 | Guaranteed change |
| --- | ---: | ---: |
| 3 links, changed | 24 | 24 |
| 3 links, same | 24 | 0 |
| 5 links, changed | 19 | 19 |
| 5 links, same | 24 | 0 |
| Total | 91 / 96 | 43 |

Threshold accuracy 94.79%; descriptive displacement-score AUC 0.97743. All 96 composed affine maps are distinct by exact coefficient comparison on the 10^-6 grid. There are 53 sub-cent groups, just 5 with changed targets. Thus a balanced same/changed count alone is not enough to make the binary contrast difficult; a model can exploit contraction magnitude without evaluating rounding phase.

**Direct counterexample at identical depth and displacement:** group affine-n5-changed-000 has exact endpoints 0.163240 and 0.168640 (rounded 0.16 and 0.17); affine-n5-same-002 has 0.355700 and 0.361100 (rounded 0.36 and 0.36). Both have displacement 0.005400. Neither displacement nor depth distinguishes their labels. Full source-bound numbers and two exact-displacement opposite-label strata are in ROUNDING-CONTRAST.json.

## Recommended prospective experiment

Keep the original data and registered evaluation unchanged. For a separate prospective test or training candidate, construct balanced same/changed pairs conditional on depth and matched sub-cent displacement; preferably keep the exact composed slope and both starts fixed and change intercept/rounding phase using valid conditional edges. Audit feasibility and distributions first. Keep paraphrases, translations, all matched counterfactuals and any equivalent laws within the same partition. Independent private evaluation must be constructed by the existing owner, not from these public examples.

Measure individual answers, both answers correct, contrast correctness conditional on both answers, and matched-pair performance versus the fixed threshold and exact solver. Report full-distribution performance separately from the intentionally hard sub-cent stratum; this audit does not estimate natural frequencies. Compare any learned intervention at matched input/target exposure and compute, alongside original retention.

## Reproduction and limits

Run `node rounding_contrast_audit.cjs` in this candidate directory. It uses the existing verifier and prompt signature parser, then runs 10 checks on the actual candidate and deliberately malformed/phase controls. The exact source was exercised twice on the pinned GitHub inputs in isolated V8, identical non-timing results, 10/10 assertions each. The first two computations together took 37 ms (excludes fetch, CLI, native runtime and training). A later readback re-executed the published source; separate Node CLI/native execution not established. No GPU job, private panel, data modification, training result or new acceptance requirement. Existing Exp owner controls selection and any qualified submission.

Source blob: `d01593632edac4e5c93f9765f74383fdc6b589c9`. Claim 7665504738.
