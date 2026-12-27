# Values mathematics: posterior bounds from provenance and revisions

Independent synthetic bilingual evaluation candidate following #232.
Fictional educational, craft and scientific material-layout comparisons.
The equal private correction-access rule is a stipulated noncompensatory
constraint. Ratings describe quality of materials, not personal worth.
This is an abstract probability and ordinal-set problem, not a model for
judging real witnesses or assigning probabilities to people's dignity.

## Evidence contract

There are exactly two mutually exclusive, exhaustive, unchanged hypotheses
H0/H1. Prior odds O=P(H1)/P(H0) lie in a positive closed interval [OL,OU].
Record timestamps refer to the same underlying state. At an inclusive cutoff,
each source contributes only its latest primary or revised observation.
A copied report, including a stale copy, is not a new evidence root.
A revision replaces its source's old observation; a later revision does not
retroactively change an earlier as-of calculation. Distinct retained root
observations are stipulated conditionally independent given each hypothesis.
For every retained observation the positive likelihood ratio LR=P(e|H1)/
P(e|H0) lies in an explicitly given interval. All LR and prior-odds values
may vary independently within their stated intervals. This rectangular
model and root labels are given assumptions, not inferred from real text.

Then the tight posterior odds interval is

    [ OL * product(LR_lower), OU * product(LR_upper) ].

Map both endpoints by O/(1+O) to an exact posterior probability interval [l,u].
This multiplication is licensed by conditional independence and rectangular
uncertainty; arbitrary marginal likelihood intervals for dependent sources
would not license the same operation. In particular, copying an LR can distort either posterior
bound by adding spurious evidence; stacking its revision double counts that root.
Neither absence of a new report nor a future report is current evidence.

## Values contract

For each H0 or H1, admit a layout if both participants have private access
to request correction of their own record. Evaluate ordinal material
quality coordinatewise. The local Pareto frontiers F0,F1 are among admitted
sets E0,E1. g/p = intersection/union of E0,E1; nf/pf = intersection/union
of F0,F1; rf = global Pareto frontier on g over both states' coordinates.
They do not depend on the precise positive posterior probabilities.
For any membership event with indicators (b0,b1), its probability is
b0*(1-P(H1))+b1*P(H1). The tight envelope over [l,u] is:

- (0,0): [0,0]
- (1,1): [1,1]
- (0,1): [l,u]
- (1,0): [1-u,1-l]

Output exact intervals for eligibility and local frontier membership; do not
turn them into scalar utilities. Unlike independent event probability
estimates, these intervals arise from the same underlying P(H1); their
endpoints cannot in general be attained simultaneously. No probability
threshold can identify rf in general, as proved by #231–232.

## Structure and checks

576 dev; 576 test; both UK/EN, split-local pairs. Each has six distinct
fictional contexts, six independently seeded value/likelihood tables per
context, two translations, eight provenance/time counterfactuals per
table-language. In each block, revisions swap roots, their timestamps swap,
and copies swap references independently; the full word multiset is unchanged.
Copies are an invariance control rather than a change in correct inference.
Dev: 2 roots, 6 records, 3 alternatives, record-first narrative rows.
Test: 3 roots, 9 records, 4 alternatives, option-first compact layout and
reversed record rows, additional correction exactly at cutoff t=5.
Six test-only tables create a never-locally-frontier robust compromise with
rotating locally dominant layouts. No shared sampled tables or scenes, but
the underlying operators and rule text are deliberately shared. These are
public test examples, not blind, and no train split or training integration.
One table per scene has point-valued prior and exact LRs (96 records per split) to reject a blanket interval-width assumption. Only 36 independent base tables per split: translations/counterfactuals are
not independent replicates. Human linguistic and semantic-overlap review
still required.

- build.py: deterministic generator with reduced rational quantities.
- oracle.py: independent literal reader checking source, copy and row
  coverage; uses all endpoint combinations and normalized two-state
  likelihood mass, plus independent strict part of weak relations.
- test_panel.py: 9 tests, all serialized examples checked, bilingual and
  word-multiset invariances, 5,000 exhaustive finite LR/assignment cases,
  512 randomized further cases, robust counterexample and strict parser.
- score.py: exact provenance/sets/posterior/event interval/complete output
  metrics, endpoint error, undercoverage and unjustified point intervals.
  Invalid rows never count as correct; target interval denominator retained.
  No empirical calibration claim.
- audit.py / DIAGNOSTICS.json: lexical overlap and mathematically wrong
  synthetic controls, not trained model predictions.
- OVERLAP-SOURCES.tsv: 175 comparable prior candidate prompt files pinned at
  Lab_Train main 0cfbaa88e2e0547b149370a82f64522e841efe20. This is not a scan
  of every repository training item; lexical overlap is not semantic overlap.

Standard library only; run from directory:

```sh
python build.py
python -m unittest -v test_panel
python audit.py > DIAGNOSTICS.json
python score.py test predictions.jsonl
```

Predictions are records with exactly id and raw (the model's JSON string).
No extra keys, noncanonical fractions, malformed intervals, unknown/duplicate
IDs or incomplete prediction coverage. Output active lists only distinct retained
source-record IDs. The scorer intentionally reports incorrect but syntactically
valid active lists as wrong, instead of silently repairing them.

## Measured CPU diagnostics

9 tests passed. All 1,152 new normalized prompts unique. Compared 195,384
prior prompts across 175 pinned files: zero normalized exact matches,
zero word-5 Jaccard pairs >=0.25, maximum 0.086957.
Each split contains 480 nonpoint and 96 point posterior targets.

Artificial controls (test, 576 rows; 5,184 interval targets):

| Control | Exact full JSON | Exact active trace | Exact posterior | Exact elig+front | Undercovered intervals |
|---|---:|---:|---:|---:|---:|
| Gold | 576 | 576 | 576 | 576 | 0 |
| Treat copies as new, keep correct trace | 24 | 576 | 24 | 40 | 1544 |
| Multiply superseded records too | 0 | 0 | 24 | 40 | 1544 |
| Ignore revisions | 0 | 0 | 16 | 32 | 2212 |
| Use future revisions | 0 | 0 | 0 | 16 | 2452 |
| Replace posterior interval by midpoint | 96 | 576 | 96 | 112 | 2176 |

A midpoint produces 2,176 unjustified point outputs among the interval
targets, not merely a posterior error. Test has 96 rows with a robust layout
that never appears on either local frontier. Exact deterministic
word-multiset ceilings: joint 144/576 in both splits, posterior 156/576
dev and 148/576 test, set-only 576/576 (positive odds do not alter set labels).
These counts measure engineered controls, not learned baselines. They show
why exact source traces, probability intervals, and value-set fields need
separate as well as joint scores.
