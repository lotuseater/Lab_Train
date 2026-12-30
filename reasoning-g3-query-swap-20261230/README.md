# Query-only counterfactual for the frozen #415 wording panel

The original #415 final label is recoverable from the focus rule's sign with no query grounding. This separate evaluation-only companion keeps the exact premise bytes, focus position, rule style, ordered formal facts and rules, and queried badge. It replaces the question's person with the other person already present in the same world. The source stays pinned at `aa2d9167dfffa09d68912577ec61077605273415` and retains its preregistered use.

There are 2,304 original/swap pairs across the same 192 worlds. Every swap is unknown under both focus signs, because the queried person's component cannot reach the goal. The original ID maps to the swapped ID with `/swap` appended and the same world ID. Both files preserve their source row order. The key records the original proof depth separately. In the new query it has no value. A query-blind focus-sign baseline gets 2,304/2,304 originals right and 0/2,304 complete pairs right. The proposed score also rejects an always-unknown strategy on the originals. These paired controls test whether a reader uses this query distinction. They do not establish general proof or entity-binding transfer.

## Readout

Evaluate the same saved endpoint and same evaluator on both #415 and this companion. Use `*-input.jsonl.gz` for prompt-only generation; the Native key files carry scorer-side formal targets and UTF-8 offsets. Report exact **complete pairs** requiring both the original and swapped answer, separately from original-only and swapped-only scores. Keep the focus-rule sign, ordered roles and slot scores separate, and report complete pairs for each. Cluster inference by the **192 base worlds**, rather than treating languages, signs, styles or swap views as independent. Keep #415's original preregistered screen unchanged and label this as a companion.

`python -B score.py ORIGINAL.jsonl SWAPPED.jsonl` expects exact aligned IDs and boolean `answer_exact`, `focus_sign_exact`, `focus_roles_exact`, and `focus_slot_exact` from the evaluator. The script rejects duplicate, missing or foreign IDs. Its output includes complete-pair and strict-world counts by language/sign/style. Each endpoint is scored separately. No #6207 scores were consulted to construct or freeze this panel.

## Verification

An independent prompt parser recovers the signed rules and both queries. A Horn satisfiability check verifies the pinned original label and accepts both assignments for every swapped query. The Native engine/grounding checker and B2 reader passed all 2,304 swapped rows. The #397 base and both #414 training files were checked at the pinned commit (89,598 total file rows counting reused base rows), with zero exact world key, normalized prompt, premise or formal intersections. Matching premise bytes with #415 evaluation is intentional.

```sh
python -B build.py --out /tmp/g3-query-swap-rebuild
diff -qr data /tmp/g3-query-swap-rebuild
python -B verify.py | cmp - AUDIT.json
python -B overlap.py | cmp - OVERLAP.json
```

Original synthetic evaluation material, CC0-1.0. No training files are included.
