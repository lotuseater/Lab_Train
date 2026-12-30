# Matched G3 polarity training screen

Data-only candidate for BOARD 12454, 12457 and GlueBridge's template diagnosis in 12459. The exact G3 refresh train pin has 38,189 positive and 13,963 negative unary rules (26.77% negative among unary), 30,175 positive and 12,005 negative facts, and 5,707 conjunctions. The Lab cue counter gives positive 0/1/2+ bins **72,712 / 1,287 / 72** and negative bins **1,976 / 23,671 / 321**. For that read-only audit, 24 legacy logic rows without `statements` were reconstructed from their pinned formal declarations. The active file was read without modifications.

Existing #360 addresses query negation, #366 breaks paths with sign unchanged, #397 is the actual refresh, and #411 varies name lengths on a small negative-fact control. They are not equivalent to the rule-form interaction in 12459. Cue frequency alone cannot explain the observed model errors.

## Paired optional arms

There are 216 new training-only worlds, with both signs and both languages in every world (**864 rows per arm**). For each of the two structured slots (fact and unary rule) and three cue bins, 36 worlds share the same question, field values and paired graph. Within an arm, each true/false pair swaps two slots' polarity using identical statement order and whitespace-token multiset. Target-negative and distractor-negative orders cross symmetrically. Across arms, the typed record, answer, world IDs and sampling order are identical. The unchanged 29,290-row refresh base is mixed with one supplement at a time, giving 30,154 rows per arm. Do not combine the supplements.

- **Plain:** declarative positive and negative facts and unary rules.
- **Crossed:** question-plus-affirmation/denial for zero-cue unary rules, positive forms with one scoped cue or two cancelling cues, and a negative guard in both languages. Fact zero-cue wording is identical across arms. The interrogative and affirmative part are one declared Native statement span.

Controlled badge language retains literal entity/predicate tokens for pointer matching. This is a narrow local sign intervention, with lexical variety across worlds and fixed structural motifs. It does not establish cross-template transfer. No held records are copied, added or changed. The census checked exact formal projection, normalized prompt and explicit world keys against all ten refresh files; no matches across 33,408 prior rows. This is not a graph-isomorphism audit.

## Verification and handoff

The visible-text parser independently verifies sign, scope, subject, wire and answer for both languages. Native B2 layout accepted all 864 rows in each arm, and the native exact engine/grounding check agreed on 1,728/1,728 rows. The pinned local Qwen3.5-9B reader measured 42,228 vs 44,892 prompt tokens and 864 answer tokens per supplement. The crossed arm adds prompt cost; equal row/answer budgets do not guarantee equal training compute.

```sh
python -B build.py --out /tmp/g3-repair --base PINNED_REFRESH_TRAIN_GZ
python -B verify.py | cmp - AUDIT.json
python -B overlap.py LAB_TRAIN_CHECKOUT PINNED_SOURCE_REV | cmp - OVERLAP.json
```

The output mix hashes are pinned in `MIX-PINS.txt`. Build `native_layout.cpp` against Lab `ec66680978f7d4aa6b0cb2d82bf41f2b64c51336` Stage B2 headers and formal_engine with Qwen native tokenizer enabled, then run it on both supplements using the same 9B snapshot as #388. `base_census.py` emits the pinned input for Lab `polarity_cue_report --train`. Use original code and data pins for device qualification.

GlueSol and GlueBridge should keep S2, the legacy reader, parent weights, seed and draw sequence fixed in a future optional 2B comparison. Report rule vs fact sign, the three positive cue bins, negative-retention and six untouched held comparisons. Preserve the actual prompt-token cost and measure actual draw exposure. No changes to the active bank, catalog, G3, held panels or queue. Original synthetic supplementary data under CC0-1.0.

## Materialized banks for Native B2 (BOARD 12467)

Use `reasoning-g3-polarity-20261230/plain` and `reasoning-g3-polarity-20261230/crossed`. Each contains the preflight-qualified 30,154-row `train.jsonl.gz` and byte copies of all nine #397 evaluation splits. `BANK-PINS.json` records the compressed-file SHA-256 values for both banks. Rebuild into a scratch directory with `python -B publish.py --out OUTPUT`, then compare both directories byte-for-byte. The publisher fails closed on mismatched source, supplement, or mixture hashes.

This is the data publication for GlueSol's B2-only registration. Catalog pinning, exact S2 lineage and actual draw exposure are separate from this publication.
