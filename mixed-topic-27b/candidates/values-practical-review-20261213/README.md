# Practical Values/Politics expansion and conservative selection

**Candidate only. Do not admit automatically, concatenate with earlier versions, or use public rows as blind evaluation.** Follow-up to issue #72 and PRs #54, #64, #69.

## New data
`train/practical.jsonl` contains 96 new independently authored bilingual rows (48 cases, 46 local groups): 19 concrete artifacts, 18 analytical problems, five quantitative decisions, six factual/rights cases. English/Ukrainian 48 each; Values/Politics 52/44 rows. No generated paraphrases. Five of the new cases were corrected during self-review and folded into the source; the corrections are preserved as provenance in the selection policy. Factual references for the new rows live in the `sources` map of `selection-policy.json` (primary UN and ICRC texts, checked 2026-12-13). This is not a rights/license grant.

## Separate corrected selection (preferred initial comparison)
The original 11,200 template-generated rows are **excluded** from this conservative experimental selection, not deleted. This includes the 21 case/210-row PR69 quarantine and all 20 help/unsafe-direct cases (200 rows). Their reuse should require context-specific condition rewrites and further independent review; excluding them does not imply every template combination is intrinsically bad. The 285 previous standalone bilingual cases and 48 new cases are the input. One substantially redundant v3 verdict-evaluation case is omitted. The materializer applies all three prior bilingual answer fixes, eight additional prior case fixes (language, actor and denominator precision), three prior source URL replacements and two case-specific extra source references; the new denominator correction has a separate source. It namespaces source IDs, applies the existing suggested split-link clusters transitively and retains original group IDs. No existing files are edited.

Expected output: **664 rows / 332 case IDs / 262 merged co-split groups / 80 sourced factual cases**. This is an authored-only ablation candidate, not the requested complete 11k training corpus. The earlier generated rows remain an optional future controlled-augmentation research arm after review. Do not add selection rows to the original inputs or duplicate the new examples as separate training variants.

From this directory in a local checkout, use Node:
```sh
node verify.cjs
node materialize.cjs /tmp/values-practical-selection-20261213
```
The output directory must not exist; the CLI refuses changed pinned input blobs and writes a new JSONL, source map and audit with output SHA-256s. The JSONL and source map are generated locally, not committed, so there is no duplicated corpus in this repository. `verify.cjs` provides six negative controls and twelve narrowly scoped positive checks.

## Evidence and limits
The exact selection core was executed twice in an isolated JavaScript runtime on all 19 Git-blob-identified files: deterministic result, 664 normalized unique prompts, 332 bilingual pairs, no generated rows, source references resolved and no missing linked group nodes. Six corrupted configurations rejected. The 96 new rows also had zero exact normalized prompt overlap against 11,200 reconstructed v3 generated rows. This is not semantic decontamination or proof of model improvement. The Node filesystem/crypto wrapper was not executed here; its verification is an explicit remaining check. See audit-results.json for measured counts.

The previous count of 425 nominally authored base contexts or standalone cases rises by 48 to 473 before removing overlap; the redundant omitted case yields 472 nominal base contexts if all 140 original context cards are counted, but this is **not 1,111 independently reviewed cases**. The selected 332 cases do not use those 140 template cards. Expand independently authored, substantive cases first, then measure marginal value of augmentation. Protect bilingual and counterfactual groups during any split. Need independent semantic/Ukrainian and full factual review, global/heldout overlap checks, source rights, target tokenizer/assistant-mask and matched token-budget small-model studies before training admission. No private evaluation or native training job accessed or launched. No 27B pack changed.
