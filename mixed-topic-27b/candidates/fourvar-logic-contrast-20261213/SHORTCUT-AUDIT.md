# Exploratory prompt-only shortcut audit (13 Dec 2026)

This is an audit of the existing TRAIN candidate, not a new holdout or a model result. Source commit 4c2317d38e0087babba8333c14422dfbfdba294e; train-candidates.jsonl Git blob 03f719371a546aab944f6f1661c0fde9548a55df, SHA-256 in existing manifest and checked by CLI. All 192 English mathematical cases, one language only to avoid pseudoreplication. No original blind cases, native job, change to the candidate or new admission.

Method: parse prompt formulas only. Character/leaf n-gram overlap, edit distance and common normalized (commutation-only) nonliteral subtree multiset Dice for equivalence/entailment; counts of clauses by variable pair and doubly sign-complemented clauses for SAT. No truth evaluation in classifier, no answer metadata as features. Gold labels are checked by bitmask truth evaluation separately. Fit a single threshold/direction/feature on 24 whole groups, test on remaining 8 (four deterministic group-index modulo folds); report correct individual answers and both-correct groups. Tie breaks deterministic by feature/threshold iteration order; chance row baseline 50% by balance. This is a post-generation diagnostic; not a preregistered evaluation, and folds do not separate signed-permutation premise classes. Feature choice is internal to each fold, no test-set threshold selection. No confidence interval or LLM performance claim.

| Family | Correct / 64 | Both correct / 32 | Positive higher / negative higher / tied on named feature |
|---|---:|---:|---:|
| Equivalence | 45 (70.31%) | 14 | subtree overlap 25 / 0 / 7 |
| Entailment | 48 (75%) | 16 | subtree overlap 28 / 0 / 4 |
| SAT | 44 (68.75%) | 15 | doubly sign-complemented clause count 22 / 3 / 7 |

Aggregate 137/192 (71.35%) rows, 45/96 groups both-correct. Two exact V8 executions agreed on all non-timing results, 291 checks per execution. The CLI SHA guard is provided for reproduction, not separately executed in Node. See shortcut-audit.cjs and shortcut-audit-results.json.

A second issue: canonicalize the premise F under simultaneous input permutations and input-bit complements (24×16 transformations, no output complement). 32 equivalence groups contain only 15 distinct NP premise classes, with 24/32 groups in repeated classes; entailment 15 classes, 27/32 groups in repeated classes. This is a premise clustering diagnostic, not full-pair equivalence or a finding of train/test leakage against another corpus.

## Decision

Keep original candidate intact as a small worked training source, but do not use it as evidence of generalization. Compared with deleting useful verified targets, cheap future generation of independent positive and negative transformations and balancing syntax-feature distributions better serves the goal. For fresh private confirmation, group by full mathematical identity and connect groups sharing signed-permutation premise classes where feasible; compare same-distribution syntax baseline and exact solver separately. For SAT use independent satisfiable/unsatisfiable construction and match count of doubly sign-complemented clauses; for equivalence/entailment require hard negatives and positives with matched subtree-similarity strata and separately generated forms (including independent negative transformations). Avoid class-balance distortion when excluding overlaps. Preserve actual independent group denominators. Review wider corpus, bilingual quality, licensing, masks and target exposures before selection; existing Exp retains pack/admission. No source-wide conclusions or model gains asserted.
