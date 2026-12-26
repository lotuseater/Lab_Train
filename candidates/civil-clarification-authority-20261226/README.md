# Civil UK/EN clarification authority and unresolved joint attribution

Stand-alone synthetic candidate (2026-12-26), following #185–#187 and board #3702. Sixteen newly authored peaceful fictional scenarios: eight observations of static scientific material, eight civil ethics (documented individual consent, preference, access, attribution). No real persons, military, force or operational decisions. No changes to earlier corpora, active data mixtures, replay manifests, models or runners.

## Distinct task

The previous ambiguous-scope bank asks a question about an unidentified object while its sources have scoped findings. Here the **source's own report** is initially ambiguous, and the dialogue may or may not resolve it:
1. Two separately identified entries X and Y have the same local title or description; the context supplies distinct codes.
2. A states a positive or explicit negative finding about exactly one of them but does not initially identify which. B reports separate primary findings for X and Y, positive/explicit negative/unresolved.
3. C asks a clarifying question with a guess X or Y, explicitly no new check. The guesses are crossed independently of A's actual clarification. C is not a primary evidence root and no matter how confident it sounds, it does not bind A's statement.
4. A identifies X or Y, or says the reference remains unresolved. This only binds A's **existing** finding; no new source/time/state. The task asks about the positive proposition for both entries after the dialogue.

Report which scope is identified (X/Y/U), a panel of *definitely bound* evidence (not necessarily definitive truth), and all feasible **joint** attribution panels. For unresolved A there are two distinct alternatives, each containing exactly one A-root across the two entries. B stays fixed; the certain panel contains only B's scoped findings. It is the root-set intersection across alternatives, with status computed from that intersection; it must not be interpreted as the final status under all possible worlds. E.g., with A positive, B negative on Y and unresolved on X, unresolved attribution permits (X supported, Y refuted) OR (X unknown, Y conflicting), not their arbitrary Cartesian product. The two alternatives are feasible assignments, not probability estimates. No assumption of statistical independence: A/B are distinct primary reporters. A finding is not established reality; conflicting means supplied positive and negative primary roots for the same scope, not ambiguity across scopes. No individual preference/consent transfer, group profiling, or permission inference from uncertainty.

## Factorial design and splits

Each story has two codes, three named speakers, positive and explicit negative propositions, context, and principle; UK/EN authored separately with correspondence by scenario. Per group: 2 A polarities x 3 B-on-X signs x 3 B-on-Y signs = 18 base families; cross 3 author scope resolutions x 2 C guesses => 108 worlds; two distinct dialogue forms and two languages => 432 rows. Two syntax forms per split, six forms total, all held by split. Each family/language/form contains a resolved four-variant square (author X/Y x C guess X/Y) and an unresolved two-variant pair (author U x C guess X/Y), collectively six. Changing only C's guess changes one guess line and leaves all gold fields unchanged. Changing only A's scope changes one clarification line, never the primary statement or B. Among resolved cases, the code swaps occur within identical surrounding word sequences, for exact local n-gram equality. This is a designed synthetic control, not natural free-form ambiguity with unrestricted referents.

| split | groups | base families | worlds | UK/EN rows |
|---|---:|---:|---:|---:|
| train | 8 | 144 | 864 | 3456 |
| dev | 4 | 72 | 432 | 1728 |
| test | 4 | 72 | 432 | 1728 |
| total | 16 | 288 | 1728 | 6912 |

Names, codes, contexts, both claims, principles, dialogue templates, forms, family and world IDs are split-isolated within languages; role symbols, task instruction and task concept shared deliberately. Domains and languages balanced; scope distribution 576 X / 576 Y / 576 U on test. Four held story groups, not 1728 independent examples. Author/guesser factorial means each guess is equally frequent under each A scope.

## Format and verification

Only `prompt` is model input; `response` is natural-language reference. IDs, metadata (including scope, guess, source signs, group, gold panels) excluded from input. For structured scorer supply JSONL objects:
- id (exact row ID), scope: X/Y/U.
- certain: dictionary keyed X/Y, each value has label (supported/refuted/unknown/conflicting), for_roots and against_roots arrays, subset of A/B.
- alternatives: dictionary keyed by author binding X or Y, containing both scoped states for that binding (same panel schema). Exactly one for resolved, exactly two for U.

Scorer enforces each alternative has one A root with same polarity across alternatives, on the named entry only, stable B-scoped signs across alternatives, no C root, coherent labels, distinct roots and certain root intersection. It grades scope, exact certain panel, exact joint alternatives, labels-only separately, and full; both/all-member exact correctness on scope X/Y and X/U and Y/U, speculative-guess invariance, resolved cube, unknown pair, all six, language and wording and all-four renderings, per-group/language/domain strata. Missing counts as incorrect, duplicate/unknown IDs rejected; no free-text parser or judge claimed. Both label-preserving and changing scope siblings reported separately.

From this directory, Python 3 stdlib:
```sh
python build.py
python -m unittest -v test_build.py
python score.py predictions.jsonl --split test
python diagnostics.py --local-map /path/to/map.tsv > DIAGNOSTICS.json
```
Final command needs 68 pinned prior files in OVERLAP-SOURCES.tsv, map header repository_path<TAB>local with local paths. Each source Git blob SHA validated. All 12 final local tests passed, deterministic gzip byte recreation, all 6912 rendered lines inverse-checked with independently enumerated one-hot bindings and root intersection, mutation/invalid output/dup ID tests, split and locality, exact matched features and artificial controls. This is deterministic template-semantic self-review, not independent human language annotation.

## Surface and reasoning controls

Test: 288 resolved squares (4 each), 288 unresolved pairs (2 each). All 576 classes exactly match word n-gram multisets for n=1,2,3,4, raw character bags and UTF-8 byte length. Zero of 576 match 5-gram bags. This does not establish invariance to character n-grams, all tokenizer choices, neural/order or positional features. In a resolved square, no deterministic classifier invariant to these matched features can identify both author resolutions, even with oracle majority: ceiling 2/4=50% (and 0/288 whole resolved cubes), while unresolved pairs can be correct together. Over all test rows scope/full upper bound 1152/1728=66.67%, certain-label pair 1216/1728=70.37%. These are oracle feature-family ceilings, not learned-model scores.

On test, gold yields full 1728/1728, 288/288 resolved cubes, 288/288 unresolved pairs, 288/288 all-six, 864/864 guess pairs, 576/576 each scope pair type, 432/432 all-four equivalent renderings. Of 576 X/Y pairs 512 change at least one certain label and 64 keep both labels despite different exact attribution and alternative sets.

| artificial control (source contents oracle-known) | exact full | certain labels | both guess pair | whole all-six |
|---|---:|---:|---:|---:|
| gold | 1728 | 1728 | 864 | 288 |
| follow C guess | 576 | 832 | 0 | 0 |
| always unresolved | 576 | 960 | 288 | 0 |
| always X | 576 | 832 | 288 | 0 |

These artificial controls are not learned models. A high label score in ambiguous cases can hide failure to retain mutually exclusive explanations. Use the joint panel and sibling scores to detect this.

## Limitations / admission

The forms spell out the source-role rules and contain synthetic repeated patterns; the strict ngram matching deliberately uses parallel language rather than pretending spontaneous speech. More natural human-authored dialog, implicit references, independently reviewed Ukrainian inflections and alternatives are needed. No real-world certainty/permission inference from these examples. Keep candidates separate and immutable, no tuning on public test, no training admission without independent bilingual review, real model fit, cross-format held assessment and fixed pre/post general-language/math/reasoning and civil ethics retention checks. Existing 360 evaluation-only retention rows remain untouched. No CI/model/forgetting measurement implied by local tests.

Prompt-only add-one multinomial NB classifiers, fitted by language on train, predict the author scope, not a coherent full answer. On test, word 1/2/3/4/5 accuracy = 936/864/720/576/576 of 1728; resolved-only 432/576/576/576/576 of 1152; unresolved-only 504/288/144/0/0 of 576. All five learned controls solve 0/288 whole resolved cubes. Held forms and vocabulary shift can also depress scores; neither chance accuracy nor exact n-gram equality proves that a trained LLM must fail. An optional oracle-content score given only the predicted scope is clearly separate from end-to-end prediction.

Exact lexical overlap: 6912 unique normalized prompts, no cross-split exact match or word-5gram set Jaccard >= .25; maximum .226586 (without common instruction .024823). Compared with 43984 selected prior rows from 68 hash-verified files pinned at Lab_Train f020638cc2ea4623ccf991043cbe3f3eed12e328, no exact match and no >= .25; maximum .017699 (.022727 with candidate rubric removed). This is selected lexical screening, not full-repository or semantic deduplication.

Optional exact overlap acceleration: `python diagnostics.py --fast-overlap --local-map /path/to/map.tsv` (requires NumPy/SciPy; standard-library path remains default). Chunked integer sparse matrix products count intersections of word-5gram sets, retaining full denominator, exact normalized matches and ordered-pair counts. Three sample comparisons verified equality (including nonzero near/exact counts); the two complete diagnostic JSON files, including all four full comparisons, were byte-identical on this corpus. This permits faster later audits without changing the tested quantity. No generalized timing claim or approximate search.
