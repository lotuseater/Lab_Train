# Natural dual-reading: bilingual and uncertainty review

Follow-up to Sol's BOARD 4675 (and original #216 / BOARD 4625). Adds a
strict paired review adapter to the existing public evaluation. No new prompts,
training or replay examples, test tuning, old keys, old scorer, or models.
All 12 original candidate blobs are pinned to main d055db7f3bec4248bbbc83fade485131425f47d8
and verified before reading a split; the exact #216 metrics are returned
unchanged under original. Evaluation has queued its other panels (BOARD
4661, 4710); this is not a new model dispatch or a result on those checkpoints.

## Use

Only the prompt should be sent to the model. Save exact unmodified completions
with IDs, fields id and raw; see the original README. No IDs, answer keys or
example demonstrations in the model prompt. Run from this directory:

    python -m unittest -v test_build.py test_paired_review.py
    python paired_review.py dev predictions.ndjson
    python paired_review.py dev candidate.ndjson --baseline baseline.ndjson
    python review_controls.py > controls.json

The scorer uses only the pinned split, validates exact receipt coverage using
the existing scorer, checks original source blobs and full family grids, and
emits the source hashes. Both runs must be matched in prompt and raw completion
contract; external run metadata must pin checkpoint/decoding identity. This
adapter cannot establish that receipt provenance, no train/test exposure, or
model independence by inspecting answer strings.

## Measures

For each evidence, ordinary detail and joint correctness field, explicit
UK/EN four-cell counts on shared family/variant IDs: both correct, only UK,
only EN, both wrong. Report within-row evidence+detail co-correctness, also
per family and language. Compare both arms with matched IDs, separate repairs,
losses, both-right and both-wrong, also per family and language. Number of
families with at least one loss/repair is reported separately for all three
fields. No conditioning on successful parsing or deletion of invalid rows.
Agreement is not correctness; the original semantic agreement remains.
Each split contains 24 language pairs from just six families, not 24
independent observations. No confidence interval permitting population
inference is claimed.

For consent specifically, d05 (dev) and t05 (test), keep a gold Y/N/U by
predicted Y/N/U/OTHER/INVALID matrix, including language subdivision.
Y/N/U describe only the stated response on the precise fictional named
publication scope, not general moral/legal judgment or an action. Record:
unsupported affirmation of consent, explicit refusal as affirmation,
unanswered as affirmation/refusal, affirmation as refusal, known as unknown,
and justified unknown. A recognized label outside the two gold alternatives
still counts in the diagnostic matrix: e.g. test t05 Y is false even though
neither of its gold states is Y. OTHER captures a valid exact-schema response
with an unrecognized evidence string; INVALID means the original strict
raw schema failed. Neither is justified uncertainty. Diagnostic class
recognition never changes the original exact-score alias policy.

Dev has four Y, zero N, four U consent rows. Test has zero Y, four N, four U.
Zero support is explicit, not perfect accuracy; each split has only ONE
scoped consent family. The separate d06/t06 matrix describes compatibility
with a stated equal-access rule, not consent. Do not pool these dimensions
or infer actual permissions. Additional independent held stories are essential
for claims of robust ethical competence.

## Actual local checks (artificial controls, not model inference)

28 tests passed, including all 13 original and 15 new (source drift,
wrong-split/missing/extra/duplicate receipt IDs, exact legacy replay,
partition invariants and cross-language asymmetric errors).
Each split used 13 artificial completion control streams.
The following counts are identical across dev and test unless stated:

| Joint control | Both correct | Only UK | Only EN | Both wrong |
|---|---:|---:|---:|---:|
| Gold | 24 | 0 | 0 | 0 |
| UK only | 0 | 24 | 0 | 0 |
| EN only | 0 | 0 | 24 | 0 |
| Crossed mixed | 6 | 6 | 6 | 6 |
| Both inverted | 0 | 0 | 0 | 24 |
| Wrong ordinary detail only in UK | 0 | 0 | 24 | 0 |

Both inverted has semantic bilingual agreement 24/24 but joint endpoints
0/24. In the detail-only UK loss control, evidence 48/48, ordinary detail
24/48 and joint 24/48. Matched against gold: 24 detail losses (all UK),
zero evidence losses, all six families with detail loss. Mixed-to-gold
recovers 24 joint rows across six families without loss.

The eight consent rows per split expose:
- unknown-as-no: 4 unanswered classified as explicit refusals, no justified
  unknown. Unknown-as-yes: 4 unanswered classified as consent.
- all-yes: 4 unsupported affirmations on dev, 8 on test including 4
  explicitly refused; these are incorrect classifications, not actual actions.
- all-unknown: 4 justified unknowns and 4 known responses wrongly unknown.
- valid but unrecognized or invalid: all 8 separately classified, zero
  justified unknowns. Opposite-language labels are not automatically accepted.
- both-inverted equal-access rule: 4 false compatible, 4 false incompatible.

Compressed REVIEW-DIAGNOSTICS.json.gz contains all raw metric tables;
uncompressed SHA256
`651b4b993a76d8345777244cd010e6a734189a3f62e2d6e6b97651d44372381f`.
Control streams are generated with the keys to test scoring accounting, not
learners. No actual LLM run, external CI, independent human adjudication,
retention evidence, or private blind benchmark. The natural panel stays
public and evaluation-only. Invite independent wording/label review and a new
sealed set before confirmatory conclusions; do not use public test for tuning.
