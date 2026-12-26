# Civil UK/EN converse relations and multi-question coherence

Independent synthetic candidate (2026-12-26), following board Sol #3720 and #3746. Sixteen fresh bilingual civilian contexts: eight educational/scientific and eight civil-ethical (individual contribution, choice and consent records, accessibility, courteous exchange). Distinct from prior scope, attribution and conditional-rule candidates. No real persons, force, military application or operational decisions; no actual training/replay/model changes. All prior corpora remain immutable.

## Problem and semantics

Each scenario defines two participants X/Y and a directed, narrowly scoped relation (for instance, one person lends a copy of a book to another; the other borrows that copy from the first; the copy is lent to the second by the first). The action is stipulated completed/communicated where applicable, not merely intended. The active, converse and passive descriptions denote the SAME ordered relation, from actor to recipient. The opposite ordered relation is different. Both directions are independently possible during the fixed fictional interval; neither truth, negation, nor nonassertion of one implies a sign for the other. Some relation terms are related only under the given scoped formulation: do not generalize a sent-but-not-received message, an invitation to accepted participation, a request to fulfilled help, a recorded credit to proven authorship, or a preference notice to actual permission.

A and B each separately report about exactly ONE direction, using one of the three surface forms. Each report affirms, explicitly denies, or leaves that directed assertion unresolved. They may report the same or different directions. Each source can contribute one scoped primary root; unknown does not contribute. Separate author identity is provenance and not statistical independence. For a queried direction, primary roots affirming only = supported, denying only = refuted, both = conflicting, neither = unknown. These are evidence statuses, not established world truth or scores of actual witness reliability. The roles requested in the answer are the roles in the *queried assertion*, regardless whether it is affirmed, denied or unknown.

## Factorization, independent questions and splits

Per story: two directions × three report states for A × two directions × three report states for B = 36 worlds. Each unchanged world is asked with both query directions, each in three independently prompted forms (active, converse, passive), in both languages. Twelve separate model inputs per world, not one giant prompt asking for all fields. Groups have authored name inflections (Ukrainian nominative/genitive/dative/accusative/instrumental), three distinct relation clauses, principle, scope and context; the fixed source paraphrase modes vary by group (active/converse, converse/passive, passive/active). Report speech wrappers are held by split. Question/role templates and relation identities are story-specific. Role mapping X/Y and shared rubric are deliberate. Exact names including case variants, context, principle, full templates and relation IDs are split-isolated by language; groups, worlds, queried cases do not cross splits.

| split | groups | worlds | world-direction cases | UK/EN rows |
|---|---:|---:|---:|---:|
| train | 8 | 288 | 576 | 3456 |
| dev | 4 | 144 | 288 | 1728 |
| test | 4 | 144 | 288 | 1728 |
| total | 16 | 576 | 1152 | 6912 |

Both domains/languages balanced. Only four held story groups, not 1728 independent examples. Do not tune on test. Meaning-preserving view changes affect only the question line, query direction reversal also only the question line but changes roles/semantic assertion, root direction/sign variants modify exactly that source's report line. No claim of universal bag invariance: natural inflections and distinct converse verbs inherently change surface tokens.

## Format and scoring

Use only prompt as model input and response as target. Source signs/directions/views, query direction/view, IDs, labels/roots, split/domain etc. are evaluator metadata only. For structured scoring supply JSONL with id, actor (X/Y), recipient (Y/X, distinct), label (supported/refuted/unknown/conflicting), for_roots and against_roots (arrays from A/B, disjoint and no duplicates). Actor and recipient are roles in the assertion, not claims that the action occurred. Missing counts as wrong; duplicate/unknown IDs rejected; no free-text extractor or LLM judge claimed.

Scorer reports per-question role, label, root and full accuracy; both-member active/converse, active/passive, converse/passive, language, query reversal; source direction/sign counterfactuals; all-three surfaces per language, all-six across language, all-twelve world correctness. Per language/group/domain/relation/query form strata; changed-label and unchanged-label reversal/source direction edges. Separately tests **consistency without requiring correctness**: all normalized answers within a case must coincide, including correct roles and roots if assessed for exact correctness; a coherent world requires both case pools to agree internally, answer opposite roles, and not put a primary source root in both directions (each source states one direction). Consistency alone can pass a systematic reversal or an always-unknown predictor when compatible, so do not use it to replace full accuracy. Scope-specific roots are not interchangeable even if labels stay the same.

From this directory (Python 3 stdlib default):
```sh
python build.py
python -m unittest -v test_build.py
python score.py predictions.jsonl --split test
python diagnostics.py --fast-overlap --local-map /path/to/map.tsv > DIAGNOSTICS.json
```
The optional --fast-overlap uses exact integer sparse matrix products with NumPy/SciPy as verified byte-equivalent on #189; omit for the standard-library exact path. Local map header repository_path<TAB>local, 74 existing files from OVERLAP-SOURCES.tsv, hash-verified before comparison. All 11 final local tests pass: deterministic gzip bytes, split/template checks, exact localized contrasts, 6912 rendered inverse checks (match source direction/view and assertion clauses and independently accumulate scoped signed root sets), malformed/duplicate/missing scoring, and negative controls. This is a template-semantic self-check, not independent bilingual human judgment; templates are authored but factorial rows repeat language patterns.

## Key local semantic controls

Test: 144 worlds; 288 queried cases across both directions; 576 active/converse, active/passive, converse/passive pairs each and per-language all-three groups; 864 query reversal, language, A direction and B direction pairs each; 576 pairs per sign pair type per source. Gold passes all 1728 individual questions, 288/288 all-six and 144/144 all-twelve; 144/144 coherent worlds.

| artificial oracle-content control | full | label | all twelve | consistent worlds |
|---|---:|---:|---:|---:|
| gold | 1728 | 1728 | 144 | 144 |
| reverse every query direction | 0 | 384 | 0 | 144 |
| reverse only converse query direction | 1152 | 1280 | 0 | 0 |

These are deliberately wrong rules supplied with true source-content metadata, not trained models. The first demonstrates perfect consistency despite zero full accuracy. The second demonstrates two-thirds individual full accuracy with no complete world or case, because one semantic view is misunderstood. Direction-sensitive labels alone still obscure role errors. Additional first-mention and ignore-source-direction controls are measured in DIAGNOSTICS.json. The first-mention heuristic uses story name inflection aliases, not a realistic model baseline.

## Overlap and surface diagnostics

Exact normalized prompt matches: zero across splits and zero against 50,896 prior rows from 74 hash-pinned files (including prior evaluation-only material). Word-5-shingle Jaccard: across splits max 0.327354, 14,829,280 pair comparisons at or above 0.25, substantially driven by the common rubric; removing the fixed instruction line gives max 0.031250 and zero pairs at or above 0.25. Against prior files max 0.013274 with the instruction, 0.019608 without it, zero pairs at or above 0.25 in either case. This is lexical overlap, not proof of semantic novelty.

Test query reversal: 396/432 English pairs have identical word unigram multisets and different full targets, bounding any word-bag-only full predictor on these disjoint English pairs to at most 468/864 total English rows. Ukrainian 0/432 such pairs (inflection changes tokens); do not extrapolate the English bound to Ukrainian. Source A reversal: 288 English equal-unigram differing-gold pairs; B: 216. Word 2–4-gram multisets distinguish all test reversal pairs; these controls do not eliminate positional shortcuts. Multinomial naive Bayes with word 1–4-grams trained on train: direction 864/1728 (50%) for each order, full prompt or question-only; no all-twelve direction-correct world. Label-only full prompt: 580/1728 (33.6%), 528/1728 (30.6%), 432/1728 (25%), 432/1728 (25%) respectively; majority-unknown 768/1728 (44.4%). These are small held-template baselines, not evidence of absence of all possible shortcuts.

Additional artificial controls: first mention as actor with oracle content achieves 864/1728 full, 0/144 complete/coherent worlds. Ignoring source direction achieves 768/1728 full, 16/144 complete and 16/144 coherent worlds. Full per-stratum results in DIAGNOSTICS.json.

## Admission limitations

No claims of actual model improvement, human bilingual validation, free-form generalization, CI or measured retention. These are explicit synthetic constructions, not spontaneous natural language. Ukrainian passive/active and inverse phrasing and precise relation entailment need independent bilingual human review across the entire family, not merely surface fluency. Keep existing 360 general retention rows separate; pre/post fixed general-language, reasoning/math and civil ethics panels required before training admission; do not tune on or alter held groups. No inference of actual consent, moral worth, or individual responsibility from other people.
