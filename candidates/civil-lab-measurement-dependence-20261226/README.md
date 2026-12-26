# Bilingual fictional notebook readings: copies, shared batches and reliability

Independent synthetic candidate for civil general-language and elementary mathematical reasoning, following board 4314, 4351 and 4355. Fictional class, art, museum, and basic science exercises involving harmless concealed cards, patterns and drawings. No conclusions about real persons, operational decisions, military settings or real observational reliability. The labels are mathematical consequences of a stipulated toy mechanism, not practical assessments of actual evidence. Previous provenance/time and root-attribution banks (#171/#175, etc.) ask qualitative evidence status and identities; they do not supply this numeric shared-batch law. The current bank is separate from scoped-notebook #204 and its #207 derived dev views. No existing source is modified and the candidate is not admitted into active training.

## Model and data

Two equally likely alternatives H and not-H; known symmetric correctness probabilities r for two first readings and s for a third (r,s are 3/4,2/3 or 2/3,3/4). The first two results are either from independent batches or a single shared-noise batch. In the shared batch, with probability 1/2 generate one reading and repeat its result for both, otherwise draw two independent readings. Conditional on H, distinct batches are independent. This preserves individual marginal accuracy without assuming that different original records are independent. The third separate reading may explicitly be skipped, and its missingness is uninformative by construction. Optional verbatim transcription of either of the first two records at the later time is not another original reading. Time concerns recording the same unchanged item. Known batch, source and accuracy metadata are *visible* in the input; no inference of such metadata or hidden assignment supplied. Source names and templates vary, and localized natural text uses active/passive forms, case variation and negation.

For a sign x, let f(x|H,r) be r when x matches H and 1-r otherwise. For the first pair a,b the independent likelihood is f(a)f(b); shared likelihood is [f(a)f(b)+1(a=b)f(a)]/2. Multiply by the third reading likelihood or 1 if skipped; Bayes posterior equals L(H)/(L(H)+L(not-H)). The reference uses rational arithmetic. An independent finite inverse parser identifies all inputs from text and counts equally likely wheel outcomes instead of using that formula. It uses the finite story/form inventory; not a general natural-language parser. All 3456 metadata/answer/weight records checked.

Output exactly three tokens: original nonempty reading count, distinct represented batch count, reduced posterior fraction n/d (even integers use /1). A missing reading is not an opposing result. Count of batches is **not** an effective sample size or a probabilistic certainty claim.

| Split | Separate story groups | Separate form families | Rows |
|---|---:|---:|---:|
| Train | 6 | 2 | 1728 |
| Dev | 3 | 2 | 864 |
| Test | 3 | 2 | 864 |

12 independently authored bilingual contexts, 48 unique fictional notebook names (same local IDs across translations), 6 paired-language form families, fully crossed 144 settings/group/language: 4 sign combinations × 3 third-reading states × 2 batch assignments × 2 accuracy permutations × 3 copy states. All variants of a story stay in the same split. Disjoint story groups, sources and form families; mathematical rule and structural layout intentionally shared, and only 12 underlying groups, not 3456 IID examples. Output metadata excluded from model input. Prior corpus audit 99 exact blob pins at Lab_Train a6734a811aa873cce7f5e315c64c4b7bfb859a05: 80,520 prior civil JSONL/gzip prompts, zero exact normalized matches, 3456 distinct new normalized prompts. All 24 context strings and a predeclared 96-prompt sample compared via word-five Jaccard to all prior prompts, maxima .01124 and .00316 respectively; no sample pairs ≥ .25. Lexical checks do not rule out semantic resemblance. 1728 unordered accuracy-swap pairs preserve lexical-token multiset (word/fraction/punctuation tokenizer, not model tokenizer) and UTF-8 byte length.

## Reproduction

```sh
python build.py
python -m unittest -v test_build
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python diagnostics.py > DIAGNOSTICS.json
python score.py predictions.jsonl --split dev
```

Python standard library except scikit-learn weak lexical baseline in diagnostics. Output JSONL id/answer, complete exact split IDs only. Strict grammar; invalid or unreduced probability receives no probability credit. An entirely malformed triple is invalid for all fields. Report per-field/joint, per-language, group macro, subgroup coverage, bilingual agreement vs both correct, paired change/invariance by batch, reliability, copy, missing, bilingual, initial sign swap and complement. No answer leakage from metadata. No test tuning or reuse as independent variants.

Expected NLL/Brier are calculated under the stipulated toy generative law: each fixed design cell (group, language, missingness, batch, reliability and copy) has its sign pattern probability (L(H)+L(not-H))/2 normalized to 1. Equal weight across design cells, not uniform signs. Weighted probability coverage, valid-only expected proper scores, infinite-NLL mass, p>=.9 confirmation coverage, P(confirm|not-H), false fraction among confirmations and valid mass given not-H reported explicitly. Actual hidden truth is not sampled, no real confidence calibration, no confidence intervals or independence assumed. Invalid predictions don't count as confirmation; always inspect coverage. Threshold fixed as diagnostic, not a decision rule for actual evidence.

## Actual local checks

10 tests pass, including all text-inverse cases, deterministic gzip, exact Bayes examples, sign complement, copy and bilingual invariance, reliability permutations, normalization, malformed outputs and exact-ID coverage. For A=B positive, r=3/4, C skipped, the independent posterior is 9/10 but shared posterior is 21/26. Opposed A/B with no C yields 1/2. Same positive shared pair is not the same as a single original 3/4 reading.

Held test = 864 rows (3 authored groups). Symbolic control accuracy, and weak word-NB fit on train only:

| Control | Original count | Batch count | Exact posterior | All three |
|---|---:|---:|---:|---:|
| Gold | 864 | 864 | 864 | 864 |
| Dedup copies but assume independent readings | 864 | 432 | 648 | 432 |
| Treat exact copy as another independent reading | 288 | 288 | 288 | 288 |
| Hard collapse a shared batch into one reading | 432 | 864 | 648 | 432 |
| Swap the accuracy parameters | 864 | 864 | 144 | 144 |
| Treat a skipped third reading as negative | 576 | 576 | 576 | 576 |
| Ignore third reading | 288 | 288 | 288 | 288 |
| Constant 1/2 posterior | 864 | 864 | 144 | 144 |
| Train-only word-NB | 352 | 520 | 144 | 36 |

Dedup-but-iid: 0/216 posterior-changing batch twins both correct, even though 648/864 single-row posterior accuracy. Hard collapse also 0/216. Wrong reliability: 0/360 changing accuracy-swap twins both correct. Copy-as-independent: 0/288 each no-copy vs A-copy and no-copy vs B-copy posterior invariant pairs both correct. Both-languages agreement 432/432 for all these symbolic controls, including word-NB; gold posterior correctness in both languages only 72/432 for word-NB. Agreement alone is not accuracy.

| Control | Toy expected NLL | Toy expected Brier | P(confirm given not-H) | Confirmation coverage |
|---|---:|---:|---:|---:|
| Gold | .512589 | .169542 | 1.389% | 8.637% |
| Dedup but iid | .523864 | .172718 | 4.688% | 19.727% |
| Copy independent | .553239 | .182624 | 3.935% | 16.985% |
| Hard collapse | .515325 | .170575 | 1.389% | 8.637% |
| Constant 1/2 | .693147 | .250000 | 0% | 0% |

Lower false-confirmation alone is not a win: constant 1/2 never confirms. These are exact-row/model-implied synthetic diagnostics, **not** real LLM, human, or remote CI results. Shared batch size two only; no claim about larger clusters, unknown provenance, noisy tags, model mismatch or the nonmonotonic larger-cluster behavior in board 4355. Future independent benign panel can introduce hidden/misbound metadata and larger toy clusters with predeclared assumptions, but preserve this panel and do not tune on test. General-language retention and authentic dev receipts remain separate prerequisites before any training decision.
