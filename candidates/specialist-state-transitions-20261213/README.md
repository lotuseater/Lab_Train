# Specialist state-transition training candidate (2026-12-13)

This original synthetic dataset supports a learned interface between language and a compositional mathematical specialist. It uses integer planar coordinates, rotations/reflections, translations and quadratic shears. No external corpus, private Lab run, or blind evaluation material was copied.

## Contents and use

- `train-candidates.jsonl`: 576 rows, 72 semantic groups, 144 ordered cases. Every ordered case has two language variants (EN/UK) and two irrelevant record-tag variants.
- `groups.json`: exact group identities, adjacent swap location, both operator orders and final states.
- `generate.cjs`: deterministic generator (seed 161213).
- `verify.cjs`: separate readback verifier and SHA-256/size checks.
- `manifest.json`: pinned content digests, counts, provenance and intake limitations.

Each of the 3 mathematical families × 3 depths (2–4) × 2 order-effect strata has exactly 4 groups. Adjacent operations are distinct; the second order is a single adjacent swap. For 36 groups the swap changes the final point; for 36 it does not. The latter is an equality **at the specified starting point**, not necessarily an identity of the two transformations everywhere. All intermediate coordinates are bounded by absolute value 120. The generator uses rejection sampling to achieve the balanced design, so the resulting distribution is deliberately not a natural sampling of transformations.

Choose the matching input and output fields:

| Training format | Input | Target |
|---|---|---|
| Final answer only | `prompt` | `answer` |
| Worked steps | `worked_prompt` | `worked_response` |

The instruction in the worked format explicitly requests intermediate states; do not train a worked trace against a request for only the final pair. The formats are alternatives for one row, not independent examples. Structured metadata can supervise a separately designed interface experiment; do not include gold prefix states or the final state in final-only model inputs.

Treat all variants of a `group_id` as one unit for partitioning and resampling. The canonical group key identifies the initial point and unordered operator multiset under the eight signed coordinate-axis permutations; exact stencil signatures characterize each degree-at-most-two individual operator. This removes the specified within-candidate coordinate relabelings; it is not a full equivalence audit of composed functions, task semantics, or other datasets.

## Verification

From this directory, use Node.js with its standard library:

```sh
node verify.cjs
# Regenerate in an isolated copy if needed, then verify again:
node generate.cjs
node verify.cjs
```

The final authored generator was executed and its data regeneration matched the published candidate content exactly. It performed 6,499 assertions. A separately implemented integer-arithmetic and prompt-readback verifier processed 576 rows, 1,728 displayed-step prefix states, 72 canonical group keys, 1,152 distinct final/worked instruction strings and 10,588 assertions. Actual validation used isolated V8, with authored wrapper I/O/hash fixtures for generation; Node CLI execution is not claimed here. The verifier's Node wrapper recomputes SHA-256 and byte lengths of the files. No training job or independent model accuracy is claimed by these checks.

The public training-case shortcut audit (144 cases, not 576 independent trials) gives 5 correct for a most-frequent constant answer, 6 for returning the start, 10 for applying only the first operation, 13 for only the last, 69 for reversing the complete chain, and 81 for ignoring quadratic shears. These are exact arithmetic diagnostics, not trained model scores. The last shortcut is especially informative: a learner needs a quadratic-only/nondegenerate stratum in any independent evaluation; aggregate accuracy can hide a missing capability.

## Intake and rights

This is a candidate, not an admitted training pack. Use a fresh independently generated, group-disjoint and preferably function-disjoint private evaluation with unseen wording, longer chains and explicit coordinate-range shifts. Include ordinary, commuting and noncommuting controls and score final-only and worked formats separately. Review tokenizer/mask, duplicate identities against the selected corpus, human language quality, and owner licensing before selection. Keep public rows out of secret evaluation. No external material or third-party license is imported; no new license is asserted by this candidate.
