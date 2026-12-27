# Values mathematics: membership probabilities and independent shape transfer

Synthetic Ukrainian/English **evaluation-only** candidate. The equal private
correction-access rule is stipulated. Ratings are ordinal quality of materials,
not the dignity or value of people. No assignment of normative weights, no
learned prediction, no model training, no choice recommendation.

## Distinct mathematical quantities

Let H be the mutually exclusive and exhaustive possible hypotheses. For a
layout x, E(h) is the set providing all three participants private access to
request correction of their own record, F(h) the local Pareto frontier of E(h).
The set labels retain the definitions of #231: g/p = intersection/union of E,
nf/pf = intersection/union of F; rf = global frontier on g comparing all
coordinates in all hypotheses. No utility sum or ranking of people.

For strictly positive, stipulated hypothesis weights w(h), define the event
probabilities

    P_elig(x) = sum_h w(h) * 1[x in E(h)] / sum_h w(h)
    P_front(x) = sum_h w(h) * 1[x in F(h)] / sum_h w(h).

These are probabilities of set membership, not scores, expected utility,
probabilities that a person deserves respect, or probabilities that a unique
best layout exists. Several layouts may be on a frontier simultaneously;
therefore the sum of membership probabilities need not be one. Always
P_front <= P_elig coordinatewise. Since all weights are positive,
P_elig=1 iff x in g, P_elig>0 iff x in p, P_front=1 iff x in nf and
P_front>0 iff x in pf. In general rf is not recovered by thresholding P_front.
For example, A has same rating 2 in two hypotheses; B has 4 and 1, C has 1
and 4, all eligible, and all participants have identical material ratings.
A lies in rf, but P_front(A)=0 under every weight assignment.
With unknown positive weights, the tight infimum/supremum for either event
is [0,0] if never, [1,1] if always, [0,1] if mixed. The endpoints may not be
attained for mixed events. No uniform-weight assumption is licensed.
Provided weights are exact synthetic inputs, not inferred from witnesses.

## Split and verification

672 dev (4 layouts, 3 hypotheses, 3 participants), 672 test (5 layouts,
5 hypotheses, 3 participants). Each split has 6 distinct scene groups, 8
independently generated tables/group, two translations, six weight permutation
counterfactuals with identical word multisets plus one unknown-weight variant.
Distinct rendering: hypothesis-first explicit rows vs option-first compact
cells. Six test-only tables explicitly use five-world rotating champions and a compromise that is never locally nondominated; their option labels and champion order are randomized. Other tables are independently sampled. No shared sampled tables, scene groups or shape between dev/test;
the underlying operator definitions necessarily remain shared. Tests are public.
48 independent generated tables per split; translations and variants are
cluster-dependent; do not treat 672 rows as independent samples. No train split.

- build.py: deterministic generation; dev/test prompts and keys separate.
- oracle.py: literal inverse reader with coordinate/coverage checks; separately
  computes weak-order relations, strict asymmetry and exact rational masses.
- test_panel.py: 8 unit tests, complete serialized matching, bilingual pairs,
  six counterfactuals, subset/event invariants, 8,192 exhaustive tiny cases,
  512 random general-shape cases with known and unknown weights and weight/world
  invariance (including up to 6 hypotheses), strict parsing and Brier control.
- score.py: exact joint/field/interval metrics, target interval containment,
  false point estimates when weights are unknown and event mixed, point coverage
  and conditional expected Brier loss for known distributions.

For a point prediction p and exact target event probability q the expected
binary Brier risk is q(1-q)+(p-q)^2. The excess over oracle is (p-q)^2;
no observed outcomes or empirically calibrated model are claimed. Risk is
reported conditional on valid singleton predictions with explicit coverage
against all known coordinates (including invalid/missing point outputs).
Do not select a model using conditional loss alone; incorrect nonpoint or
invalid outputs must remain visible. Unknown-weight interval correctness
is not Brier-scored and must be assessed separately.

- audit.py / DIAGNOSTICS.json: lexical overlap, exact word-multiset ceiling,
  deliberately wrong artificial controls; not learned baselines.
- OVERLAP-SOURCES.tsv: 173 pinned prior comparable candidate prompt files,
  including #231; base main b99bd57c52f158e107a6a02b0c7459d58a8ca3c1.
  Does not cover all repository training data or non-text candidate schemas.

Run from the candidate directory (standard library only):

```sh
python build.py
python -m unittest -v test_panel
python audit.py > DIAGNOSTICS.json
python score.py test predictions.jsonl
```

Prediction rows consist of id and raw (a JSON string). Missing/duplicate
prediction IDs are rejected. The scorer validates exact reduced fraction
strings in [0,1] and interval ordering. Lexical screening does not establish
semantic deduplication or natural-language quality; external human language
review is still needed.

## Measured CPU diagnostics

Eight tests passed, including complete inverse/label comparison. All
1,344 normalized new prompts unique; 194,040 prior prompts across 173
pinned files, zero exact normalized matches and zero word-5-gram Jaccard
pairs >=0.25 (maximum 0.019643).

| Artificial control | Dev exact joint /672 | Test exact joint /672 | Test known-point coverage | Test conditional excess Brier |
|---|---:|---:|---:|---:|
| Gold | 672 | 672 | 1.000 | 0 |
| Uniform weights, including unknown | 14 | 0 | 1.000 | 0.012133 |
| Frontier membership = eligibility | 190 | 60 | 1.000 | 0.074479 |
| Global robust membership as certain local membership | 56 | 14 | 1.000 | 0.112381 |
| Ignore given weights, always return unknown bounds | 108 | 96 | 0.214583 | 0 |

The final row demonstrates why conditional score alone cannot judge a model:
only 21.46% of known probability coordinates receive a point prediction, and
the rest are unresolved despite zero conditional Brier regret. On the 96
unknown-weight test rows, 754 mixed event coordinates exist; uniform weights
report unjustified point estimates on all 754. Cross-only robust alternatives
occur in 84/672 test records, and rf differs from pf in 658/672.
On known-weight records, exact deterministic word-multiset ceilings are
126/576 dev and 100/576 test for joint output; set-only ceiling is 576/576
because changing positive weights cannot change the set labels. These are
in-sample mathematical ceilings, not trained classifiers or model scores.
