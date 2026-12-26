# Bilingual paired correctness and arm-blind review audit (dev only)

Civil general language / mathematical reasoning; no new training examples, no operational content. Follow-up to Sol board 4278, earlier #202/#203/#204, and Evaluation 4299. Add-only auxiliary diagnostics, not an official native grader replacement. No model run, independent human review, test access or remote CI.

## Paired correctness

Run one panel per process, with **complete exact dev IDs** and predictions as JSONL with only id and answer (a string). Frozen whole-answer scores are reused from each panel's source. For general language, use precisely the original accepted aliases, not the later expanded normalization. Native receipt whole/first/official and clean-stop metrics remain distinct; use the earlier verified receipt bridges before interpreting real runs. Raw prediction file provenance is not authenticated by this auxiliary tool.

```sh
python pair_audit.py order predictions.jsonl
python pair_audit.py quant before.jsonl --after after.jsonl
python controls.py all > DIAGNOSTICS.json
python -m unittest -v test_audit
python -m unittest -v test_blind
```

Panel identifiers and exact dev source sizes:

| Panel | Existing dev rows | UK/EN pairs | Story groups |
|---|---:|---:|---:|
| order (#203, source #201) | 4608 | 2304 | 4 |
| notebook (#204) | 3072 | 1536 | 6 |
| quant (#197) | 96 | 48 | 16 |
| rule (#198) | 224 | 112 | 16 |
| general (original retention) | 180 | 90 | 15 |
| Total | 8180 | 4090 | not a pooled IID sample |

Grouping is exact by frozen group/world/condition/task/order keys, not prompt similarity or array position. English and Ukrainian references must map to the same authored concept. Count both correct, UK only, EN only, neither. Partition neither into same known wrong concept, different known wrong concepts, UK unmapped, EN unmapped and both unmapped. Report raw equality for both-unmapped separately, never as semantic agreement. Known agreement and both-known have explicit total pair denominator. Do not choose an answer by language majority.

For formal panels, comparable concepts are finite localized labels or strict numeric tuples; a legitimate undefined notebook slot is a member of a valid tuple, not unparsed output. For general-language answers the only cross-language concept map is the current/alternate authored world aliases; other strings remain unmapped, even if a human might recognize an equivalent answer. For boundary/rule panels, wrong-language spellings and transliteration are not silently accepted. No fuzzy matching, new alias or free-prose semantic verdict. Compare before/after only on exact same panel IDs; also report correctness/known-wrong transitions, group macro and strata. Retain raw receipts and frozen official scores separately. This is a development diagnosis, not a causal estimate of training or a noninferiority claim.

60 prior source blob hashes are pinned at Lab_Train e7388d8cf4f2db09130bfa6a9c9bec62b5e9c6aa; all checked against the remote tree. No held-out test or train input is used. Order variants are derived views, not new observations. Groups and variants are correlated. Controls use synthetic gold, same/different wrong known concept where available, deliberately unknown strings, one-language success, and prior display-order heuristic. If no two distinct mapped wrong concepts exist, the different-wrong control abstains with an unmapped string rather than inventing a mapping.

## Actual local controls

62,092 synthetic predicted rows scored across five dev panels with per-language and total frozen-score parity checked in every control. 12 local unit tests (7 pair, 5 blinding). Selected results:

- Last-A-in-display-order: 2304/2304 known agreement; 1632 both correct, 672 both wrong **same** known label, zero single-language success or different wrong. This refines #203, not a new model result.
- Order always same known wrong: 2304/2304 agreement, zero correct; different known wrong: 2304/2304 both wrong with different labels; exact same arbitrary prose: 2304/2304 raw equality, **zero** known agreement.
- Rule transliteration diagnostic: replace exactly the 16 UK gold `невідомо` dev answers with `nevidomo`; 96 both correct, 16 EN only, zero UK only or neither; original frozen strict result 208/224. Do not change official native grader. #203 separately checked the native grader.
- Notebook same wrong: 1536/1536 same known wrong concept; different wrong: 1536/1536 different known wrong concepts. The general panel's 90 alternate-world wrong pairs are mapped but arbitrary equal prose is not.
- Gold-to-EN-only control moves every pair from both-correct to EN-only, with no marginal accuracy ambiguity. See DIAGNOSTICS.json for all counts and controls.

## Arm-blind manual review wrapper for #202

Owner workflow, with the existing gold-free private review source packet from #202 (`semantic.py --review-packet ...`). Use only authentic authorized raw records locally: do NOT publish any real raw output, source packet, key, identity lookup or human ratings.

```sh
python blind.py keygen /private/owner.key
python blind.py emit /private/source.jsonl /private/owner.key a /private/reviewer-a.jsonl
python blind.py emit /private/source.jsonl /private/owner.key b /private/reviewer-b.jsonl
# Send each reviewer only their own projection and rubric using an authorized private route.
python blind.py reconcile /private/source.jsonl /private/owner.key /private/reviewer-a.jsonl /private/ratings-a.jsonl /private/reviewer-b.jsonl /private/ratings-b.jsonl
```

Private source must satisfy #202 exact prompt membership, output bound, digests and rubric. Each reviewer receives only opaque per-slot HMAC ID, prompt (entire source/time/version trace remains visible), raw output, finish reason, rubric and public record digest. No original ID, arm/model/answer key or expected label is exported. Keygen exclusively creates a private 32-byte random secret (0600 on Linux). Slots have distinct IDs and pseudorandom order; original order is immaterial. Keep the owner key private. Avoid sending a shared projection, original packet or decoded mapping to reviewers. Outputs themselves can contain identifying clues; this is explicit-metadata/order blinding, not absolute anonymity or authentication.

Review schema = #202 review.py fields with arm/id removed and review_id added; bind record_sha256 to the exact shown packet. Reviewer named consistently across their complete packet. Preserve independent original ratings, literal span offsets in the exact output and notes; then reconcile on owner's side via existing validated #202 reconciliation. Foreign or duplicate ID, altered prompt, packet/order drift, wrong digest, incomplete ratings, identical reviewer identity and invalid literal spans fail closed. Report disagreement and any cannot_determine axis from either reviewer independently of agreement. Old rubric's finite categories remain unchanged. Synthetic test annotations are deliberately unresolved and explicitly not human evidence. No review identities or ratings verified.

## Next actual measurements

Six quant/rule dev native requests were still present in queue but no matching claim/result refs at checkpoint read; do not duplicate them. When a valid receipt arrives, first match raw ID/prompt and checkpoint ancestry via #199/#200/#203, report frozen scores with actual coverage, then apply language-pair diagnostics to the exact same dev outputs. For 9B evaluation (board 4299) compare each host to its own original/parent before comparing common IDs across host sizes. Require ordinary general-skill diagnostics, multiple seeds and matched training budgets before retention conclusions. Public test remains untouched for tuning.
