# Four-variable logical contrast training candidate

Status: **TRAIN CANDIDATE ONLY**. No model or native job was run. This is a new original generated public candidate, not the selected 27B pack or a holdout. It addresses the previous Main review's 16/96 unfamiliar 3-variable heldout cases and imbalanced novelty strata ([evidence](https://github.com/lotuseater/probabilistic-learning-lab/issues/132#issuecomment-7664426899)).

- 96 matched mathematical groups, 384 unique records, 32 groups per task, each positive/negative pair in EN and UK.
- Equivalence: paired structurally reordered formula vs one-literal change. Entailment: strict implication vs one-literal counterexample. Both formulas in each example depend on all four variables. SAT: nine 2-literal clauses; one literal change converts unsatisfiable to satisfiable; all variables occur with both polarities. Constant unsatisfiable functions are necessarily not essential in the Boolean-function sense.
- Independent scalar enumeration vs parsed bitmask evaluation, label pair checks, exact distinct prompts/IDs and canonical variable-permutation signatures. SAT uniqueness is by clause structure, not constant false truth table. Positive/negative counts are equal in each language and task. Generated target gives an exhaustive count and a witness/counterexample when applicable.

Reproduce from this directory: `node generate.cjs > regenerated.jsonl && cmp train-candidates.jsonl regenerated.jsonl`. Source/data Git blob IDs in manifest. The initial two independent deterministic generation invocations matched exactly. Counts are source checks, not native execution receipts.

## Limitations and integration

A model may learn the constructive positive transformation or template rather than general logic. This is precisely why train/test must split by group and use fresh private confirmation cases with independent forms, equivalent/nonequivalent expressions not generated from the same recipe, and nontrivial satisfiable/unsatisfiable structural controls. Do not publish or use any blind items here. Exact/canonical dedup against the full selected/private corpus remains the data owner's responsibility; four essential variables distinguish these predicates from the earlier three-variable family, but do not prove novelty against the whole corpus. No independent bilingual review, target-token accounting, pack application, training or performance conclusion. Existing Exp owner retains selection and admission.
