# W72 plus chance evidence

Requested in BOARD 12235 for the proposed opt-in Stage A bank `formal-v1-w72-evmix`. No sentences, subjects, family/depth fields, names, or source row bytes were changed.

| Output | Rows | Content |
| --- | ---: | --- |
| `train` | 34,172 | All 20,000 W72 rows plus 14,172 W72 chance-evidence rows, shuffled once with seed 12235 |
| `dev` | 1,852 | W72 dev (256) then chance-evidence dev (1,596), both in source order |
| `held_all` | 768 | W72 original, identical gzip bytes |
| `other` | 768 | W72 original, identical gzip bytes |
| `held_evidence` | 684 | Chance-evidence original, identical gzip bytes |
| `held_tollens` | 480 | Optional tollens readback, identical gzip bytes, no tollens training rows added |

The train mix has 6,667 logic, 6,666 counts, and 20,839 ahead rows, of which 14,172 are evidence examples. The existing evidence rows reuse W72 training source worlds by design. There are 20,000 distinct source-world keys in the train inventory, fewer than the 34,172 rows. Leave row weighting to the registered recipe and report actual exposure by subject and evidence family/depth. The mixed dev total is evidence-heavy; retain separate registered W72 logic/counts/ahead and evidence-family comparisons for the no-forgetting decision.

No training row shares an exact normalized prompt, typed wire record, or recorded source-world key with a dev or held row. Historical held files have shared source worlds with dev; these relations are counted in `LEAKAGE.json`. In particular, `held_all` and `other` include 256 W72 dev worlds with different wording. Use paired comparisons with the exact same legacy rows, and avoid interpreting the held files as mutually independent panels or tuning against them.

## Rebuild and verify

```sh
python -B build.py --out /tmp/w72-evmix-rebuild
diff -qr data /tmp/w72-evmix-rebuild
python -B verify.py | cmp - LEAKAGE.json
```

The existing `w72-chance-evidence/native_check.cpp` checks native formal parsing, exact gold answers, and grounding for every output row. Build it with the Lab `formal_engine.cpp` and Lab include path (C++23), then pipe `python -B native_input.py` into the checker. All 38,724 rows and its shared-effect negative control passed locally on Lab code `ec66680978f7d4aa6b0cb2d82bf41f2b64c51336`.

`data/MANIFEST.json` pins the catalog paths and SHA-256 digests, source files, and train/dev family counts. This pack preserves the source materials' original terms. Reasoning owns registration and matched d576 runs. This change does not launch or modify a run.
