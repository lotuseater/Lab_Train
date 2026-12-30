# Fresh rule-wording evaluation for the G3 repair

BOARD 12481/12496 requested an independent check because historical `words`/ `held_all` helped identify the failing styles. This package is **evaluation-only** and separate from the six historical guards and the #413/#414 training screen. Its manifest SHA-256 was published in BOARD 12499 before Data inspected either #6207 result. Use the pinned bytes for all matching endpoints.

The panel has **192 new rooted formal worlds**, each crossed with English/Ukrainian, a positive/negative focus rule, and three surfaces. The 2,304 rows keep exact rule arguments, wording of nonfocus statements, sentence slots and query fixed across surfaces. The changed clause alone is a neutral declarative, an interrogative with an explicit affirmative or negative consequent, or a double-negation wrapper around the asserted rule. In the negative double wrapper there is an additional denial in the consequent. Treat cue count and surface category as separate attributes. The independently drafted renderer introduces fresh strings and role ledgers. It does not establish generalization to a randomly sampled human author.

Each world has one queried proof of depth 2–5 and disjoint distractor chains. Across signs only the focus consequent changes sign. Within each sign all surface renderings have the same signed formal wire and answer. The Native held files carry exact UTF-8 boundaries, target slot, label, and the ordered formal records. Pass only `prompt` from the `*-input` files to a text model. For a native B2 read, retain the full keys scorer-side and only evaluate saved endpoints. No train split is supplied.

## Predeclared reading

Compare the saved plain/crossed #6207 endpoints with the same evaluator, identical row IDs and same decoder settings. For each row export the following booleans from the actual evaluator: `focus_exact` (target rule sign **and both ordered roles** correct), `problem_exact` (complete formal parse), and `answer_exact` (selected hard answer). Use #6203's historical triples and sign checks separately. Missing rows, duplicates and shortened panels invalidate this endpoint comparison. An endpoint trained without this file must stay read-only.

Run `python -B assess.py PLAIN.jsonl CROSSED.jsonl` on aligned exports with `id` and these three booleans. Primary improvement is positive paired focus-slot change on the two targeted surfaces pooled over signs and languages, supported by a 95% world-bootstrap interval wholly above zero. Check all four neutral language/sign focus cells independently. A lower interval endpoint below −3 percentage points leaves no-harm unresolved. Report complete parse and hard-answer changes, the separate sign/language/surface cells, and exact complete parse on all three surfaces for the same world/sign/language. Report the residual neutral-to-targeted gaps at both endpoints on this paired panel and keep the six original held gates in force. This screen concerns repair transfer and does not identify the original refresh cause.

## Verification

The independent prompt parser checks exact formal targets and statement boundaries, then derives the answer by backward proof search. Native engine/grounding agreed on all 2,304 rows. Local Native B2 accepted 1,152/1,152 per language, zero layout skips. The scoped overlap ledger checks exact prompts, formal records, world IDs, role-normalized focus phrases and comparable disjoint-chain shapes against the pinned #397 and #413 files. It checked 35,136 prior rows and 61,414 source rule phrases with zero matches. None of those prior worlds met the disjoint-chain shape predicate, so shape comparison within that scope supplies no further comparable cases. The audit does not test arbitrary paraphrase equivalence.

```sh
python -B build.py --out /tmp/g3-unseen-eval
diff -qr data /tmp/g3-unseen-eval
python -B verify.py | cmp - AUDIT.json
python -B overlap.py LAB_TRAIN_CHECKOUT PINNED_REVISION | cmp - OVERLAP.json
```

Original synthetic data, CC0-1.0. No training or queue changes.
