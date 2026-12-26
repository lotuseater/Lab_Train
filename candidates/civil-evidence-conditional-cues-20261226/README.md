# Civil UK/EN conditional evidence: direction and surface-cue contrasts

Candidate only: no active training/replay manifest, no GPU or LLM runs. New
fictional peaceful education, crafts, culture and everyday inspection examples.
This is a general logic/evidence task, not real-world decision-making,
military material or a change to the existing formal Stage C bank.

## Evidence semantics

One exact, stipulated, one-way Boolean implication relates two properties P
and Q of a fictional item. Query Q. One source reports P and a separate source
reports Q. A report is positive, checked negative, or missing. An observation
root may support or refute Q by deductive consequence under the stated rule;
the direct Q observation contributes its own root. Treat each source in isolation:
contradictory roots do not cause logical explosion, cancel each other, or imply
both rule directions. The rule is a shared stipulated premise, not another
independent observation or a probability model. We classify the evidence status,
not the real-world truth of Q. The four labels are supported (positive only),
refuted (negative only), unknown (neither), conflicting (both).
Counts refer to the two observation roots conditional on the rule, not
probabilistic independence of conclusions. A missing observation is not absence.

## Composition, counterfactuals and splits

12 authored bilingual groups (6 train / 3 dev / 3 test); 216 distinct logical
worlds: 2 rule directions x 3 P reports x 3 Q reports per group. Each world
appears in two languages, two rule orders (antecedent-first/consequent-first),
two report styles (plain / negation-cue-containing but same truth value), and
two report orders. This yields 3,456 rows: 1,728/864/864. Labels are
1,152 supported, 1,152 refuted, 768 unknown, 384 conflicting; not uniform:
majority baseline 1/3 (uniform random 1/4). Every wording/order stratum has
the same full 18-world factorial, with counts 6/6/4/2.
Report names, full rule/question/observation frames and groups are disjoint
across splits; the task grammar and four-state contract are deliberately shared.
In each group the plain and negation-marker report style preserves the same
observed meaning. The negation marker occurs in both positive and negative
observed reports (e.g. there is no doubt). This is not a complete inventory
of negation scope, modal, quantifier, or signed-antecedent constructions.

Every direction-counterfactual pair has exactly the same normalized unordered
word bag (1,728/1,728 pairs); reported facts and assessment request unchanged.
768 direction pairs change label; 1,152 change label or root counts.
All syntax, report-style, source-order, and language flips preserve gold
label/counts for a fixed world. Do not treat the rows as independent samples.

The only model input is **prompt**. All other fields, notably id, direction,
syntax, style, order, first_sign, second_sign, roots/counts, answer,
case/group ID and split, are evaluation or target metadata. The supplied test
is a public diagnostic, not a private benchmark; never include it in training.

## Local reproducibility (Python 3, standard library)

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/local.tsv
    python score.py predictions.jsonl --split test

local.tsv maps repository_path to local file in two tab-separated columns.
OVERLAP-SOURCES.tsv records 21 prior-file paths and blob hashes at Lab_Train
main 512fec9c95e87b5c6f0426354c1a526709e7b12a; diagnostics verifies local bytes.
Prediction JSONL requires id, label, support_count, against_count. Scorer
reports label-only and exact label+counts, both-correct pairs for each
changed/invariant axis (direction, syntax, style, order, language), and
per-group scores. Missing predictions fail, even on invariant pairs.

## Recorded tests and diagnostics

- 12/12 local tests pass; a separate template inverse parser derives evidence
  through exhaustive enumeration of the two-property Boolean models of
  each observation and rule, 3,456/3,456 rows. It does not use the latent axes
  or the generator's classification function for derivation, but shares
  the authored text templates. This is not independent NLP comprehension.
- Exact duplicates within new rows and vs 10,904 selected prior rows: zero.
  Cross-split max normalized word 5-gram set Jaccard .03624; prior .02136;
  zero pairs at .25 or above. This is not full repository semantic dedup.
- Train-only multinomial NB word 1/2/3-gram held-label accuracy (432 per
  language/split): UK dev 196/160/168; test 188/172/144. EN dev 246/256/224;
  test 232/240/200 (see DIAGNOSTICS.json). All six models got **0/96 both
  labels correct** on changed-direction pairs in each language/split.
  Thus single-row accuracy is substantially misleading here; the result
  does NOT establish absence of all shortcuts. The higher-than-majority
  single-row score can be driven by directly observed target evidence.
- Source language and scope self-reviewed, still no independent native
  speaker or blind model review for this package. No test of actual host
  learning, transfer, retention or CI. Shared Boolean rule grammar and token
  frames may still simplify task difficulty. Need additional signed rules,
  natural discourse, unequal evidence source counts and varied temporal
  scope, and independent private held groups before broad conclusions.

Motivated by attention board rows 3200/3201 (order and negation cues) and
prior civilian rows 3196/3197. This bank complements, not replaces or
duplicates, existing formal datasets; no changes to Stage C. Precondition
integration on independent bilingual review (board 3218 requests #170 and
#171 separately), disjoint human-written held data, paired exact scoring,
and equal-token controls for unrelated general bilingual language skills,
math/science and reasoning retention. No admission follows from self-review.
