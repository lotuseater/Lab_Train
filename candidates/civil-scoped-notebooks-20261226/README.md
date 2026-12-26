# Civil scoped notebooks (UK/EN), 2026-12-26

Candidate-only synthetic language data for general mathematical reasoning and source/version scope. Fictional peaceful classroom, scientific, artistic and community puzzles; all numbers are local hypothetical definitions, not real measurements or records. Motivated by board 4178, 4191, 4192, 4210, 4222. No operational or military tasks. No admission to a mixture, training job, model evaluation, or modification of earlier data.

## Semantics and split

Two independently authored notebooks define P and Q. At 09:00 both initial entries apply. At 11:00 a signed owner correction changes exactly one symbol in one notebook, by replacement or withdrawal; an unapproved draft in the other notebook proposes identical content but takes no effect. An optional 12:00 forwarding contains copies of both initial entries, not new definitions. Query at 09:00 or 12:30, with one notebook selected explicitly and the other excluded. Withdrawal is undefined (?), not zero; don't borrow from the other notebook. The requested formula is P+Q, P-Q or P*Q. Selection and calculation are separate prompts, with no teacher selection in calculation input.

24 newly authored bilingual story groups × 2 languages × 128 crossed settings × 2 tasks = 12,288 records. Seven binary axes: numerical regime (small/large mixed signs), signed owner, changed symbol, replace/withdraw, requested notebook, as-of time, archival copy. Counts below include both languages and both tasks.

| Split | Story groups | Form families | Rows |
|---|---:|---:|---:|
| train | 12 | 4 | 6144 |
| dev | 6 | 2 | 3072 |
| test | 6 | 2 | 3072 |

Each language has half the rows. Each split includes all three operations, equally across groups, and all crossed factors. Groups, names (including genitive forms), notebook titles, context texts and form-family IDs are disjoint across splits. The common instructions and formal grammar are intentionally shared. Active/passive, different record order, negation, and grammatical case variation occur in the manually authored forms. These are 24 independent story designs, not 12,288 independent statistical observations; within-group variants and translations are correlated.

Input: only `prompt`. Keep `id` for joining the predictions after inference; all other fields (including `selected`, `answer`, axes and split) are evaluation metadata, never model input. Group all variants and both languages in the same split. Candidate train only; dev/test are held out from training. Do not select on test; use development for choices. Output for select is exactly two whitespace-separated signed integers or ? (P then Q); compute exactly one signed integer or ?. No explanation, extra output, or missing IDs. 

## Reproduce, validate and score

From this directory (Python 3, standard library except scikit-learn for the diagnostic):

```sh
python build.py
python -m unittest -v test_build
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python diagnostics.py > DIAGNOSTICS.json
python score.py --split test predictions.jsonl
```

Predictions are JSONL with exactly the fields id and answer, one per requested split ID. The evaluator reports exact selection, individual slot accuracy, exact computation, missing recall and false abstention, joint correctness, arithmetic conditional on correct separately predicted selection, consistency of computation with predicted selection (which can be wrong), bilingual agreement vs both correct, paired both-correct for changed/invariant axes and macro-by-story. Denominators are explicit in counts. Pair statistics are not independent samples. Invalid output counts as incorrect.

Local 8/8 tests passed, including byte-exact regeneration of all six gzip files, 12,288 text-derived inverse validations, cross-split disjointness, all aligned copy/translation invariants, malformed record mutations and strict scoring. Owner-swap and scope-swap prompts match token multiset and UTF-8 byte length (6,144 unordered pairs per axis), despite often changing the answer. The inverse reads actual text and computes with separate arithmetic, but uses known story vocabulary and a finite format; this is not independently annotated natural-language inference. Source strings were self-reviewed; no independent human bilingual review yet.

`OVERLAP-SOURCES.tsv` pins 87 prior civil JSONL/gzip source files by Git blob SHA, at Lab_Train main a112e25bda9fa227d901b10c6224f8a9dfd8e1a6. Diagnostics require a checkout containing those exact blobs. All 12,288 normalized new prompts unique, zero exact normalized matches against 59,016 prior prompts. Against that same prior set, word-5-shingle Jaccard maximum 0 for all 48 new context strings; 0.0105263 for the predetermined 192 full prompts (both languages, both owners and tasks; small, P, replace, scope A, current, no copy). No sampled pair at or above 0.25. Lexical audit is not a semantic uniqueness proof and covers this pinned civil corpus only.

## Diagnostic controls (not LLM results)

Held-out test: 1,536 selection prompts and 1,536 computation prompts. The following are deliberate symbolic mistakes using the generation metadata, except the word-unigram NB which sees prompt alone and is fit only on train, separately by language/task (fixed vectorizer and classifier, no dev/test tuning).

| Control | Selection | Computation | Owner-changed selection pairs, both correct |
|---|---:|---:|---:|
| Correct reference | 1536 / 1536 | 1536 / 1536 | 384 / 384 |
| Ignore amendment (stale) | 1152 / 1536 | 1152 / 1536 | 0 / 384 |
| Apply valid amendment globally | 1152 / 1536 | 1152 / 1536 | 0 / 384 |
| Apply draft instead of signed | 768 / 1536 | 768 / 1536 | 0 / 384 |
| Treat archival copy as latest | 1344 / 1536 | 1344 / 1536 | 192 / 384 |
| Always add, select correctly | 1536 / 1536 | 640 / 1536 | 384 / 384 |
| Always unknown | 0 / 1536 | 192 / 1536 | 0 / 384 |
| Train-only word NB | 9 / 1536 | 183 / 1536 | 0 / 384 |

Always unknown gets all 192 missing computation answers but fails all 1,344 defined computations. Copy-is-latest gets only 576/768 copy-invariant computation pairs both correct. Arithmetic alone is not evidence of correct scope resolution; separate metrics expose these failures. NB is a weak surface check, not proof of absence of all shortcuts. These finite templates and tiny numeric worlds do not guarantee transfer; need independent prose review and model-level dev evaluation, including general-language retention, before admission. No GPU/LLM run and no remote CI claimed.
