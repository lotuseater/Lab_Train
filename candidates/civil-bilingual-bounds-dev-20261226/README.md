# Bilingual dev coverage, conservative intervals and stratified review

Civil general language and mathematical reasoning only; follow-up to #205 and board 4338. No new independent training items, frozen grade changes, held-out test use, model runs or human ratings. Three source blobs pinned here, including the previous audit source manifest that verifies its nested sources.

## Unconditional denominators

All 8,180 existing dev rows / 4,090 bilingual pairs across order, notebook, quant, rule, general. Use one panel per process. Require complete exact dev IDs. Reuse exact grade and finite known concept from #205: each language output is exact (1), mapped wrong (0), or unmapped ([0,1]). Exact and known wrong stay fixed by the existing grammar. Both-correct bounds for a pair multiply the two lower/upper endpoints. Sum across every pair, never only those with recognized mappings. For paired before/after, subtract the before upper from the after lower, and vice versa, then sum with identical IDs. Report language-specific mapped counts, pair coverage, group/family and group macro. These are sensitivity envelopes conditional on the grammar, not confidence intervals, claims of human meaning, retention claims or automatic adjudication. A human could disagree even with the fixed grammar, which is outside the envelope's assumptions.

```sh
python bounds.py score rule /private/before.jsonl --after /private/after.jsonl
python controls.py all > DIAGNOSTICS.json
python -m unittest -v test_bounds
```

Predictions are JSONL id/answer, complete per arm. Preserve separate authentic native receipt and exact official scores. Synthetic controls on all five panels and seven tests (including exhaustive 9 joint status and 81 transition cases) verify the formulas. Rule transliteration example: 16 UK gold `невідомо` replaced by `nevidomo`, all EN correct. Frozen both-correct 96/112, both mapped 96/112; possible both-correct [96,112], change from gold [-16,0]. No extra official credit. If all UK outputs are deliberately unmapped and EN gold, known pair coverage is zero and the envelope is [0,N], not a perfect or zero semantic score. Named wrong predictions give fixed zero when both-correct is impossible.

## Stratified arm-blind human review (owner only)

For all five panels, draw paired groups by predeclared task family and four exact/mapped-wrong/unmapped statuses (UK/EN before/after). A private 32-byte key HMAC-ranks pairs without replacement, bound to the complete exact prediction contents; cap per stratum, preserve both languages and arms, report sampling fractions. Do not shop for a key or sample after seeing reviewer judgments. Keep manifest, raw outputs, private key, identity mapping and reconciled ratings private. Only quant-dev currently has the existing #202 manual rubric and packet validation; no claim of review support for other four panels. Use authentic before/after raw records and the complete #202 gold-free source packet for quant. The prepare step revalidates all inputs and regenerates the exact selection before exporting a subset for #205 separate reviewer projections.

```sh
B=../civil-bilingual-pair-audit-20261226/blind.py
python "$B" keygen /private/key
python bounds.py sample quant /private/before.jsonl /private/after.jsonl /private/key --cap 2 /private/manifest.json
python bounds.py prepare /private/manifest.json /private/full-source.jsonl /private/key /private/chosen.jsonl
python "$B" emit /private/chosen.jsonl /private/key a /private/a.jsonl
python "$B" emit /private/chosen.jsonl /private/key b /private/b.jsonl
# Separate independent reviewers use existing validated rubric. Then, on owner side:
python "$B" reconcile /private/chosen.jsonl /private/key /private/a.jsonl /private/ratings-a.jsonl /private/b.jsonl /private/ratings-b.jsonl > /private/reconciled.json
python bounds.py ratings /private/manifest.json /private/reconciled.json
```

Report reviewer disagreement and unresolved judgments by language and stratum, preserve original ratings. Slot-specific HMAC IDs hide explicit arm and record identity; content can still reveal clues; this does not authenticate human independence. Rating summary expects #205 validated reconciliation, not an authenticated claim of human judgment. No automatic tightening of intervals or official score. A future review should report nonresponse, sample coverage, uncertainty and reviewer independence before any generalization. No real review performed in these controls.
