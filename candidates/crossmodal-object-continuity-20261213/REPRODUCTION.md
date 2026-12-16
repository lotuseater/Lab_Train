# Reproduction and shortcut audit (additive to immutable PR3)

Original train.jsonl Git blob 3a7beda4e13a05a917a7dc3612b5a67d692a2020. The generator and audit functions in reproduce.mjs were executed in the authoring V8 environment, producing byte-identical JSONL and exact constraint validation on all 672 records. Four corrupt input fixtures were rejected (row missing, label wrong, duplicate ID, invalid queried marker). The Node file-I/O wrapper is provided for reuse but not executed in native Node here. Run `node reproduce.mjs` in this directory to check the original data without rewriting it.

## Results

- 56 directed initial arrangements, but only **28 unordered marker-pair components** (two nominal groups per component). For a pair-disjoint split, keep both reversed arrangements, both languages, queries and all observation counterfactuals together; component membership in audit.json.
- Fixed row-index modulo 12 lookup: 448/672 (66.67%). Strip IDs/metadata from model inputs; shuffle examples independently of targets before packing, retain audit group IDs outside model messages.
- Final-marker-only lookup: 448/672 (66.67%). Final marker plus queried identity: **672/672 (100%)**. Therefore PR3 is simple identity/readability scaffolding, NOT evidence of temporal reasoning. Earlier frames are unnecessary for solving every row. The separate temporal-evidence constraint candidate is intended to require more than this.
- These are exact public-row lookup diagnostics, not measured model accuracy. The entire candidate is public TRAIN ONLY; no independent validation claim, no native model execution, no selected-pack mutation. Exp retains private cross-corpus overlap, rights, tokenizer/masking and admission checks.
