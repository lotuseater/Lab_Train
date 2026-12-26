# Civil text candidate nonlexical structural audit (board 3232)

A separate CPU-only diagnostic of candidates #170 (ethics and evidence),
#171 (report-time/provenance), #172 (conditional direction). No example or
training manifest changes. 12 pinned blobs verified in Lab_Train main
1a0ae7fbb349a637f3aeb68a2431e3b8bf2e7c2e and checked locally on every run.
6,912 rows across candidates, not independent observations. Only benign civilian
prompts already in those candidates were used.

    python audit.py > RESULTS.json
    python -m unittest -v

Python 3 with scikit-learn 1.8.0. Four prespecified simple classifiers for
each bank and language: global/position shape features x logistic regression
or bounded random forest. Train split only for feature-vector vocabulary,
scaling and fit; no held tuning. Fixed random_state 26. Model inputs count
characters, bytes, tokens, token lengths, punctuation, case, digits,
surface-token repetition/types (no identities), and optionally those counts
by line/sentence position. Repeated-token count is only an identity-free
proxy for mention multiplicity, not entity identification or linguistic
parsing. No words, metadata, labels, case IDs or answers as model inputs.
Prediction pairing and grouping use metadata after prediction.
Scoring: correctness, majority-from-train, opposite-label both-correct,
group-specific counts. On #170 all different-label pairs within same narrative
template (not independent); #171 changed-label cutoff twins; #172 changed-label
direction twins. Test has three story groups per bank for #171/#172;
independent sample size is group count, not rows or pairs.

## Results (test, both languages, each of the four classifiers)

| Bank | UK row accuracy | EN row accuracy | Opposite-label pair both correct |
|----|----|----|----|
| #170 evidence | 25% | 25% | 0/576 each |
| #170 ethics | 50% | 50% | 0/96 each |
| #171 | 25% | 25% | 0/90 each |
| #172 | 31.0–48.6% | 44.7–55.1% | 0/96 each |

#172 majority baseline 33.3%; global forest accuracy 210/432 UK and 238/432 EN.
The new bank DOES have usable surface length/shape cues for marginal labels.
They do not suffice to solve changed-direction pairs in these controls. Do not
declare shortcut-free. #170/#171 chance-level results only falsify these
specific feature/classifier choices on these small group splits. No claim
about unrestricted models. Do not tune existing public test post hoc: next
candidate pre-register a separate shape-matched held challenge, vary length
independently of evidence meaning, keep counterfactual pair both-right and
group-level scores. Also obtain independent model and human linguistic review
and general-capability retention control before any training admission.
Three local tests check feature identity invariance, position sensitivity and
pinned inputs/result totals; no LLM, external CI or native pod run.
