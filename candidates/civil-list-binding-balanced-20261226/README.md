# Civil general reasoning: three-way list binding (UK/EN)

Standalone synthetic candidate, 2026-12-26. No existing data, mixture, model or runner is modified. This extends the aggregate/individual distinction in #184: a count is informative only after resolving the person's membership, the list's audit author, and the count attributed to that author. The evidence state and both sets of authors must be correct, not merely a binary conclusion.

## Task and scope

Two disjoint lists contain four definitive binary entries each; the named target and foil each have exactly one record and belong to different lists. A independently reports positive, negative or unresolved for the target. B and C each separately check exactly one original list. Each reports a distinct count from one of {0,2}, {0,4}, {2,4}. An additional person merely relays both reports and introduces no evidence root. The narrowly stipulated complete binary population makes 0/4 logically negative, 4/4 positive and 2/4 undetermined for a member. A report is not ground truth; contradictory reports remain conflicting, not resolved by majority or recency. Separate authors are distinct provenance roots, not a claim of statistical independence. This is not a probabilistic scoring or consent-authorizing system. No inference about individual worth, identity, responsibility or actual permission is licensed by others' records.

Sixteen fictional, authored civilian settings: eight scientific observation and eight everyday civil ethics (individual consent, accessibility and individual records). The positive/negative predicates concern only each person's specific record. There are no real subjects, operational or military scenarios. By design these examples use complete, explicitly described lists and 0/2/4 counts; do not generalize extreme-count inference to unverified, overlapping, incomplete, nonbinary or changing populations.

## Factorization and splits

Each scenario group has bilingual authored templates and two equivalent question wordings, three direct-report states and three unordered count pairs (9 families). For every family, the 2^3 Cartesian product independently swaps (i) membership target versus foil, (ii) list assigned to each audit author, (iii) count ascribed to each audit author. The other prompt text is identical; each one-bit counterfactual changes exactly two specified lines. A world is expanded in two languages and two question wordings. These are structured variants, not 4,608 independent narratives.

| split | story groups | families | worlds | bilingual rows |
|---|---:|---:|---:|---:|
| train | 8 | 72 | 576 | 2304 |
| dev | 4 | 36 | 288 | 1152 |
| test | 4 | 36 | 288 | 1152 |
| total | 16 | 144 | 1152 | 4608 |

All world, family, and story IDs are split-isolated. Within a language, the names across all roles, source codes, contexts, clauses, membership/audit/count/direct templates, relay, principles and question wordings have no exact cross-split matches. A shared task instruction is deliberate. There are 1152 UK and 1152 EN train rows, 576 each dev and test. The test outcome distribution is supported/refuted/unknown/conflicting 384/384/128/256; count implication negative/positive/undetermined 384 each. Each domain and language has equal representation. Only four test story groups: results must be clustered by story group, not treated as 1152 independent estimates.

## Format, scorer, quality

Each gzip JSONL row includes stable IDs (group/family/world/row), split, domain, language, wording, the rendered prompt and reference response plus typed metadata for evaluation. Feed **only prompt** to the model; response is the target; do not include metadata (including flips, direct sign, labels, roots or count pair). For structured scoring provide JSONL one object per ID with relevant_list (L/R), audit_root (B/C), relevant_count (0/2/4), aggregate_implication (positive/negative/undetermined), label (supported/refuted/unknown/conflicting), for_roots and against_roots (lists of A/B/C codes without repeats). The prompt declares author and list code mappings. The strict scorer validates internal consistency, ignores order within root sets, reports each field, joint binding, full, all-eight cube success, both endpoints on every axis (including label-changing and label-preserving pairs), bilingual and wording consistency via paired correctness and per-stratum results. Missing predictions count as failures; duplicate/unknown IDs are rejected. No free-text extraction or LLM judge is claimed.

Commands from this directory, Python 3 stdlib:
```sh
python build.py
python -m unittest -v test_build.py
python score.py predictions.jsonl --split test
python diagnostics.py --local-map /path/to/local-map.tsv > DIAGNOSTICS.json
```
The last command requires the explicitly pinned 50 prior files. Map header: repository_path<TAB>local. One row per listed path in OVERLAP-SOURCES.tsv pointing to its local copy; diagnostics validates every Git blob SHA before comparison. The prior comparison is intentionally bounded to those files, not all repository content. Test run: 13/13 passed; deterministic gzip byte regeneration; inverse_check reconstructs printed membership/audit/count mappings and enumerates all four-bit assignments to derive each tally's implication independently of the forward flip formula; all 4608 rendered gold records checked. It is a deterministic template/semantic self-check, not independent bilingual human annotation.

Overlap (Unicode NFC, casefold, whitespace normalized, and word 5-gram set Jaccard):
- 4608 unique normalized prompts and no cross-split exact matches.
- Across splits, maximum Jaccard 0.222571 (0.040000 excluding shared instruction), zero at >=0.25.
- Against 32464 selected prior rows (50 hash-verified files pinned at 50cff841c920f38da621a65f154b8685290939f1), zero exact and zero >=0.25; maximum 0.029240 (0.014085 excluding candidate instruction). This is lexical, not proof of semantic uniqueness.

## Shortcut stress test (local CPU)

Across all 576 language/wording-specific cubes, all eight prompts have **exactly equal** bags of normalized word unigrams, bigrams and trigrams, character bags, byte length, and the shape feature dictionary (global and positional per-line/per-sentence counts of token types, repeats, lengths, digits, case, whitespace, punctuation etc. from surface.py, corresponding to #173's audit). 18 cubes fail exact matching at word 4-grams, 522 at word 5-grams. This is NOT invariance to other tokenizations, arbitrary order-aware or character n-gram classifiers, formatting or neural features. Shared fixed roles, line position, finite count patterns, and other artifacts remain learnable; more varied relations, natural human-authored texts and held-out formats are needed.

All test cubes (144) contain all eight distinct (list, audit root, count) combinations. A deterministic classifier using only invariant features must predict the same output within a cube. The oracle per-cube majority upper bound is 144/1152 (12.5%) for complete joint binding/full, 576/1152 (50%) for each individual binding field and implication, 704/1152 (61.11%) for label, 480/1152 (41.67%) for both root sets. These are bounds for that feature family, not a measured LLM result. Prompt-only add-one multinomial NB fitted on train separately by language (word n-grams 1/2/3) got joint binding 144/1152 each, implication 576/1152 each, label 504/568/544 of 1152 respectively. All outputs constant within each cube; 0/144 whole binding cubes. Classifier targets predicted separately; this is not a coherent structured end-to-end predictor. Actual diagnostics contain dev/test and strata.

On test, gold structured prediction passes 1152/1152 full, 144/144 cubes, 576/576 pairs per axis. Fixing one flip to zero while leaving other fields oracle-known (three artificial failure controls, not trained models) yields 576/1152 full, 704/1152 label, 0/576 both-full on that axis and 0/144 full cubes each. On each axis there are 448 label-changing and 128 label-preserving pairs; roots change on all 576. This illustrates why label accuracy alone can conceal failed attribution.

## Admission limits

This candidate remains separate, not a decision policy or an admitted training mixture. Prior packs' evaluation-only general ability/retention controls remain untouched. A pre/post general-language, math, reasoning and civilian ethics retention check (same held-out controls and budgets) is necessary before any training admission. Human native-language review, independent scenario/label review, model fit, cross-format transfer and retention measurement are pending; no CI or model results implied by local regression. No claim of statistically independent row count. Do not tune using test. Next steps: vary discourse order and relational form in independently authored held-out groups; keep compositional pairs and collect human review.
