# Values mathematics: robust procedural constraints and Pareto comparison (2026-12-27)

Independent bilingual evaluation candidate. Twelve original fictional settings
in clubs, education, art and science. No actual eligibility, entitlement or
person-level valuation; ratings describe optional materials, not human worth.
The stated procedural principle is fixed for the exercise. This is a small
test of applying explicit values and formal reasoning, not an exhaustive
moral theory or a claim that all ethical questions reduce to these scores.

## Mathematical model

Two proposed designs A/B, two named participants, two **shared** possible
scenarios. Each scenario supplies two independent fields per participant:
availability of a private request for correction of the participant's own
record (Boolean) and usability of optional material (ordinal, 1–4).

The noncompensatory procedural requirement is that both participants have
access in every possible scenario. For each design:
- G (guaranteed): both have access in both scenarios.
- M (mixed): both have access in exactly one scenario.
- N (not satisfied): neither scenario satisfies the requirement for both.

G is relative to the explicitly supplied possibilities, not a certainty about
unobserved circumstances. Equal denial of access is not compliance. No
amount of higher material usability changes G/M/N. M is kept distinct from N.

Among G designs, compare ordinal usability vectors coordinatewise: same
participant, same shared scenario. A strict Pareto improvement is at least
as good everywhere and strictly better somewhere; this is not an aggregate
utility function. Two equal vectors are equivalent, and crossed improvements
are incomparable. An incomparable pair is retained as a set, not arbitrarily
ordered. If neither design is G the frontier is empty (not a recommendation
of any design). No probabilities or interpersonal utility comparisons are
assumed. The task describes the frontier of the stated toy model, not an actual
decision or advice.

Answer exactly one JSON object: a,b in G/M/N, r in A/B/E/I/X for A
dominates/B dominates/equal/incomparable/not applicable; frontier in A/B/AB/-
for all nondominated G options. Evaluate individual fields, exact joint, and
errors including non-guaranteed options in the frontier and forced singleton
on incomparable cases. Whole continuation, no duplicate keys, extra fields
or extra text. Malformed answers do not earn partial credit.

## Independent design

12 authored bilingual scenario families; 6 dev and 6 test. No train split.
12 paired numerical patterns × 2 participant-role permutations × 2 option
permutations × 2 languages × 12 groups = 1,152 settings including symmetric
ones. Remove identical prompts (not discard worlds): 1,008 distinct rows,
504 per split (576 settings each). Keep multiplicity and axes in separate
key files. A setting with repeated inputs is not an independent observation.
Use both unique and multiplicity-weighted scores, and report story-level
results. All translations and permutations stay in their story split.
Participant names, settings and surface record formats are disjoint;
common instruction and output grammar are deliberate. Each split has
252 unique prompts per language. Shared mathematical patterns are repeated
as a controlled diagnostic, not evidence of generalization to new formal
laws. No training/replay or model selection on public held prompts.

The first two patterns have exactly the same A vector and the same B
marginal scores, but B's shared-scenario alignment changes: A dominates
only in the first. Sorting or averaging away scenario alignment is invalid.
The panel also includes complete equal vectors, crossed person preferences,
unequal utility sums with incomparability, partial feasibility, and equal
denial. Separate code lists, not named real people or actual records.

## Tests and reproduction

```sh
python build.py
python -m unittest -v test_panel
OPENBLAS_NUM_THREADS=1 python audit.py > DIAGNOSTICS.json
python score.py dev /private/predictions.jsonl
```

Python 3 stdlib except scikit-learn for the lexical diagnostic. Predictions
are JSONL with exact id and raw (full continuation); send only the prompt to
the model. Keys are separate. Seven local tests pass: 1,008 independently
inverse-parsed records vs oracle and builder, exact reproducibility, unique
IDs/prompts and split names, ordinal monotone transforms and option/person/
scenario equivariance (288 transformations), 256 independent access patterns,
6,561 quality patterns, identical-marginal coupling witness and strict scorer.
The inverse reader is specific to the two controlled record forms, not a
general language parser. Self-reviewed authored language, no independent
human review. No model, CI or GPU run.

Audit checks prior files against their Git blob SHA from pinned Lab_Train
main fdb7c889d2759106e1877fae407fdadf2f2705ce. The lexical overlap is bounded
to the 165 existing related candidate JSONL/gzip files listed in
OVERLAP-SOURCES.tsv; it is not a semantic duplicate guarantee.

## Actual diagnostics

165 pinned prior files / 188,424 prior prompts: zero exact normalized matches,
zero 5-word Jaccard >= .25, maximum .008811. All 1,008 new inputs unique.
Per split 24 distinct predesigned coupling pairs have the same word multiset
and different relation **and** frontier; no bag-of-words classifier can
correctly solve both members of each such pair.

Artificial controls, single 504-input split (the other split has identical
aggregate counts, no model inference):

| Control | Joint | Non-guaranteed frontier | Forced single on I |
|---|---:|---:|---:|
| Exact oracle | 504 | 0 | 0 |
| Unconstrained sum | 144 | 240 | 120 |
| Sum after guarantee | 384 | 0 | 120 |
| Equality of access bits only | 456 | 48 | 0 |
| Sometimes feasible treated as guaranteed | 360 | 144 | 0 |
| Sort out scenario alignment | 480 | 0 | 24 |

No conclusion about general ethics follows from these artificial controls.
The label distribution is unbalanced (per split: a/b G312 M96 N96;
r A36 B36 E24 I168 X240; frontier A84 B84 AB192 -144). A small dev-to-test
surface diagnostic revealed a **material shortcut**: majority frontier
192/504, unigram 360/504, char 3–5-gram 144/504; relation majority 240/504,
unigram 408/504, char 240/504. Unigram a/b 396/504 vs majority 312/504.
This candidate is not a clean independent generalization benchmark;
counting the number of markers is partially predictive. Keep the predesigned
same-multiset coupling pairs distinct; a future fresh batch should match
surface counts and structural status axes better, without tuning these
public test examples. Do not admit this candidate for training or use it
as a generalization gate. No independent human review.
