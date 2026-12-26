# Civil overlapping quantifiers and report revision — UK/EN

Independent candidate, 2026-12-26, civil language track. Fictional everyday,
educational, scientific and civil ethics examples only. No real personal
records, military subjects, force, targeting or operational decisions. No
existing corpus, training mixture, runner or model changed. **Not automatically
admitted to training or replay; dev/test must not be sampled for either.**
Public, authored holdouts are not private blind evaluation.

## New semantics

Three named entries X,Y,Z each have a stipulated binary property in a fixed
record. A's 09:00 report gives a quantifier over X,Y. A's authenticated 11:00
correction replaces that report, not the underlying event. B independently
reports a quantifier over Y,Z; C separately reports a checked positive,
checked negative or undetermined finding on Y. R at 11:10 merely forwards
A's early report; R adds no observation and cannot restore the old report.
Different authors give separate provenance, not statistical independence.

Four quantifiers: both (count=2), neither (count=0), at least one (count>=1,
possibly both), not both (count<2, possibly neither). Unknown C gives no
constraint, unlike explicit negative. The exercise explicitly stipulates
that current findings must hold together as Boolean constraints. Enumerate
the eight joint assignments to X,Y,Z. For one requested record, classify
the proposition as yes (present in all consistent assignments), no (absent
in all), unknown (both possible), or inconsistent (no joint assignment).
Inconsistent is not proof of any proposition; this is logical consistency
under stipulated premises, not a calibrated estimate of truth or source
reliability. Individual recorded preferences or attribution fields do not
prove permission for other uses, responsibility, or human worth.

Distinct from #184/#188 (exact count and list membership), #181/#182
(time and patch ownership), #189/#190 (ambiguous reference and assignments),
and #198 (single local literal rule): here two quantified claims overlap,
and must compose with a separately scoped finding and owner-authorized
supersession. Example: at least one of X/Y has a mark, neither Y/Z has it,
and C has no finding on Y. X must have the mark. Swapping A's early and
corrected quantifiers can refute X without changing the prompt's word
multiset. The shared semantic instructions intentionally make the target
formal task explicit; this is not a free-form human judgment dataset.

## Authored composition and splits

16 independent authored story groups (8 science, 8 civil-ethical), with
separate Ukrainian and English formulations in stories.psv. 8 source-form
families (4 train, 2 dev, 2 test); use active, passive, genitive source names,
quote-fronting, report-style text and nonchronological presentation. The
source identities, record names, contexts, groups, and template families
are disjoint across splits. Vocabulary, instructions and logical operator
schema are necessarily shared. No claim of statistically independent draws.

For each story: A's operative quantifier (4) × B's quantifier (4) × C's state
(3) × requested X/Y/Z (3) × language (2) = 288 inputs. A's old quantifier is
the complement of its operative one; the two swap in paired counterfactuals.
There are 2,304 unique unordered A-swap pairs, exactly matched in casefolded
word multiset and UTF-8 byte length. The early-copy relay references, rather
than quotes, A's initial finding, so it adds no extra lexical token cues.
B is also varied independently in complementary pairs.

| split | story groups | UK rows | EN rows | total |
|---|---:|---:|---:|---:|
| train | 8 | 1152 | 1152 | 2304 |
| dev | 4 | 576 | 576 | 1152 |
| test | 4 | 576 | 576 | 1152 |

Only prompt is model input. All other fields (including symbolic labels,
IDs, world_mask, target, and split) are metadata for scoring/validation.
Finite labels are yes/no/unknown/inconsistent or так/ні/невідомо/несумісно.
Per-language test labels are 136 yes, 136 no, 112 unknown, 192 inconsistent
(majority 33.33%); the unequal frequencies follow the full factorial
rather than selecting balanced outcomes post hoc.

## Reproduce and score

Python 3.12, standard library for generation, validation and scoring.
Diagnostics additionally uses scikit-learn 1.8.0.

    python build.py
    python -m unittest -v test_build
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python diagnostics.py > DIAGNOSTICS.json
    python score.py --split test predictions.jsonl

The scorer requires all and only the split IDs with textual answers;
case-insensitive trimmed exact answer. It reports groups, label/language
and domain counts, translation pairs, all-three-query joint correctness,
changed and invariant A/B complementary pairs. On each language's test
there are 168 changed and 120 invariant pairs for A, and likewise for B.
A more discriminating stratum is defined before model inference: remove
one constraint by taking the union over complementary quantifiers.
'Requires current/second' means the true label changes after removing A/B;
'requires both' means either removal changes it. Each language has
200 requires-A, 200 requires-B, 40 requires-both test inputs, overlapping,
not independent sampling units. Report the raw group counts, not an IID
confidence interval over repeated rows.

Seven local unit tests include all 4,608 rendered-context inverse checks,
source/time mutations, split separation, translation and exact pair word
multiset/byte length, scorer and deterministic file checks. The separate
template-aware reader identifies scope, source, and timestamp from the
rendered text, then enumerates truth assignments using explicit counts
rather than the builder's bitmasks. It is not a generic language model or
independent human annotation. Both languages and eight forms self-reviewed;
no independent linguistic review, LLM outputs, CI or model training.

## Duplicate and surface check

OVERLAP-SOURCES.tsv pins all 81 previous civil JSONL/GZip blobs in
Lab_Train main 4fb9d3b975e3a0062f660a80bc1e84425b60fd5e. All 54,408 prior
prompts read with blob hash verification; no normalized full-prompt match,
4,608 new normalized prompts unique. Word-5 Jaccard bounded audit: all
32 authored contexts and 64 prespecified complete prompts
(A=all/notall, B=some, C=unknown, X query) versus all prior prompts.
This lexical check is not semantic decontamination, and does not cover
unrelated directories or original pretraining. See DIAGNOSTICS.json.

Weak controls (fit only on train; fixed features/settings, separately by
language, report dev and test without tuning). Test:

| control | UK / 576 | EN / 576 | A changed pairs UK / 168; EN / 168 |
|---|---:|---:|---:|
| majority | 192 | 192 | 0; 0 |
| word unigram NB | 243 | 184 | 0; 0 |
| char 3-5gram logistic | 229 | 231 | 0; 1 |
| stale original A (oracle other fields) | 240 | 240 | 0; 0 |
| ignore B (oracle A/C) | 376 | 376 | 112; 112 |

The last control shows why even A-swap scores alone are insufficient:
omitting the second report gets 65.28% correct and solves 112 A-swap
pairs in either language, but 0/200 requires-B, 0/40 requires-both,
and 0/168 B-changed pairs. The requires-both stratum is itself label-imbalanced:
majority gets 24/40 (both languages), so pair metrics and per-label breakdown
remain necessary. The lexical controls do not establish absence
of stronger shortcuts; character-position cues and the explicit rule,
fixed scope topology, small story groups and synthetic forms are limitations.
For any later training admission first seek independent linguistic and
semantic review, train-only sampling, compare raw whole-answer and paired
composition results alongside general retention; no tuning on this test.
