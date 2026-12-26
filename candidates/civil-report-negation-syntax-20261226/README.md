# Civil UK/EN report-act negation, proposition polarity and syntax transfer

Separate synthetic candidate, 2026-12-26; response to Sol's board #3608 and #185 follow-up. No existing datasets, training/replay mixtures, models or runners modified. Sixteen newly authored fictional civilian scenarios: eight science/static observations, eight civil ethics (documented consent, individual preferences, accessibility, individual attribution). No real subjects, military or operational decisions. This bank tests linguistic evidence assessment, not a complete ethics or truth benchmark.

## Distinction

Two separate primary reporters A and B each describe the same stipulated fixed record/object/observation. Distinct provenance roots are not statistical independence (e.g., both readers may see the same form). An explicitly dependent relay only repeats reporter A and adds no root. Each report contains two clauses corresponding to a proposition P and its explicit complement not-P. Exactly one clause is asserted, or neither is asserted. No assertion of P is **not** an assertion of not-P. For both-unasserted reports, no scoped finding is supplied; it does not imply absence, refusal, permission, intent or a person's character. The evidence status is not ground truth. We do not infer consent from a report; the ethical principles address personal choice, access and equal dignity.

Each question asks the status of either P or not-P. The relative evidence state is supported (one or more roots assert the queried claim, none its complement), refuted (opposite only), conflicting (both), or unknown (neither). Every primary root is partitioned into for, against, and unresolved; no relay root. In particular reversing a query swaps for/against and preserves unresolved; all-unknown or conflicting label may remain unchanged, but conflicting root attribution must reverse.

## Split and contrasts

Each group has separately authored Ukrainian/English contexts, opposite claims, reporter names (Ukrainian nominative/genitive/instrumental), relay and principle. Eight held grammar forms across the corpus: t1–t4 train, d1–d2 dev, e1–e2 test, in both languages. They vary active/passive, quote-fronting, noun/verb report clauses, case, and claim order. Each story has two assigned forms, each world/query renders each form in both A→B and B→A report order and both languages. This is a deliberately explicit synthetic assertion-act grammar; no hidden annotation of free natural speech. All groups, worlds, cases, forms and exact source name/claim/story templates are split-disjoint (shared task instruction and A/B role codes deliberate). There are four held test groups, not 576 independent samples; cluster by story group.

| split | groups | report worlds | queried cases | rows |
|---|---:|---:|---:|---:|
| train | 8 | 72 | 144 | 1152 |
| dev | 4 | 36 | 72 | 576 |
| test | 4 | 36 | 72 | 576 |
| total | 16 | 144 | 288 | 2304 |

Each case has eight meaning-preserving variants (two syntax forms x two report orders x two languages). Across each held split: 288 pairs each for language, syntax, order and query polarity; 192 pairs for each of P↔not-P, P↔unasserted, not-P↔unasserted for each source. One source change modifies only its two-clause report line; changing query sign modifies only the query line. Order, syntax and language preserve all typed outcomes. On each test source, P↔not-P changes all 192 labels and roots; not-P↔unasserted changes 128 labels but all 192 root partitions. Query sign changes 192 labels and 256 root partitions out of 288. Status distribution test supported/refuted/unknown/conflicting = 192/192/64/128. Science/ethics and both languages equally represented.

## Format and verification

Each gzip JSONL row has IDs, group/domain/split, language, form/style/order, source signs, query_sign, prompt and natural-language response plus typed gold. Use **only prompt as input** and response as supervised target. All other metadata is for evaluation only. The structured scorer takes JSONL predictions with id, label, for_roots, against_roots, unresolved_roots. Root arrays must partition A/B exactly once and agree with label. It scores full and field/stratum, both endpoints of each contrast (separately label-changing and label-preserving), all eight equivalent variants, and both root partitions. No LLM judge or extraction from unstructured answers is claimed. Duplicate/unknown IDs rejected; missing counted as failures. The "both_full" key under variants means all eight (generic group success).

From this directory, Python 3 stdlib:
```sh
python build.py
python -m unittest -v test_build.py
python score.py predictions.jsonl --split test
python diagnostics.py --local-map /path/to/map.tsv > DIAGNOSTICS.json
```
The last command needs 56 pinned prior files with map header repository_path<TAB>local. Every map path in OVERLAP-SOURCES.tsv is verified against its Git blob SHA by diagnostics. Actual final local tests 11/11 pass: deterministic gzip bytes, IDs/split isolation, all 2304 inverse checks from printed assert/nonassert clauses, typed gold, localized counterfactuals, unigram invariance, duplicate/invalid/missing predictions and negative controls. The inverse parser matches the two independently typed act clauses (rejects duplicate sources, double assertions or mismatches), not the forward sign formula. This is an automated semantic/template self-check, not independent human judgment of naturalness.

Lexical overlap:
- 2304 unique normalized prompts. No exact cross-split matches.
- Whole prompts: max set word-5gram Jaccard 0.252688, 256 ordered cross-split pairs >=0.25, attributable to the shared rubric. Remove that final line: maximum 0.029630, zero >=0.25. Both measurements are retained, not a claim of zero full-prompt near matches.
- Compared with 37072 prior rows across 56 hash-verified files at Lab_Train commit 7ac58aac1d82c09e5aee8c7999cd00b35b5c1bef: zero exact or >=0.25 word5 matches; max 0.014337 (0.008547 without candidate rubric). This comparison is selected and lexical, not all-repo or semantic deduplication.

## Shortcut and semantic-failure controls (local CPU)

On test, all 192/192 P↔not-P pairs for **each** author have exactly equal normalized word unigram multisets; 48/192 each also match word bigram and trigram bags. All 288 order variants match unigrams; n-grams beyond unigram, query changes, syntax and translations are not universally invariant. Fix uncertain-source mask, scenario, query, syntax, language, and order: all 256 resulting test classes (64 classes of size 4, 128 of size 2, 64 singletons) match unigram multisets. Even an oracle per-class majority invariant-feature classifier is bounded by 256/576=44.44% full, 320/576=55.56% label. This is not an upper bound for order-aware, subword, arbitrary feature or LLM predictors.

Separate add-one multinomial NB using prompt-only train n-grams, by language: held test 1/2/3-gram joint full = 74/64/70 of 576; all-eight success 0/72 each. Independently fitted label-only NB = 190/188/192 of 576. These are actual local lexical baselines, not a trained LLM or model-retention result. The grammar is held out by construction; unknown vocabulary is ignored in the NB, so low scores can also reflect vocabulary/domain shift.

| Oracle-informed artificial control | label | full partition | all 8 variants |
|---|---:|---:|---:|
| gold | 576/576 | 576/576 | 72/72 |
| read no assertion as explicit negative of P | 384/576 | 256/576 | 32/72 |
| read no assertion as explicit positive of P | 384/576 | 256/576 | 32/72 |
| ignore query negation | 384/576 | 320/576 | 40/72 |

Both wrong nonassertion controls pass 0/192 both-full not-P↔unasserted pairs for each author, despite 2/3 aggregate label accuracy. Ignoring query negation passes only 32/288 both-full query pairs (the all-unresolved cases); a mere label accuracy hides conflicting attribution failures. Gold passes every contrast. See DIAGNOSTICS.json for per-language, per-domain, and per-contrast metrics.

## Limitations and next work

This candidate is not admitted to training and must not be tuned on test. Test transfer is synthetic and only four authored scenarios/two held constructions; more human-authored natural utterances with implicatures, free word order and multiple clauses, and independent bilingual human review are needed. No model fit, CI result, human reviewer, or retention measurement claimed. Prior separate 360 evaluation-only retention controls untouched; retain general language/math/reasoning and civil ethics tests before/after any candidate mix, with same held conditions and budgets. Surface similarity cannot establish semantic uniqueness. No inference about actual consent, group merit or actual decision permission.
