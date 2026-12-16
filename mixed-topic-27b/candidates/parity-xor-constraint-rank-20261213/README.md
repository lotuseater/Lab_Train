# Parity with multi-variable XOR evidence

Four true equations over GF(2), with all unknown variables covered and exactly the same row rank and number of solutions. For each matched contrast, the number of variables, equation sizes, sorted column incidence counts and complete right-hand-side vector are identical. The target is EVEN, ODD or UNKNOWN. A second right-hand-side contrast reverses both determined labels, without changing the matrices.

The mathematical criterion is whether the all-ones query vector lies in the row span of the constraint matrix. If it does, XOR the corresponding equations to compute total parity; otherwise two feasible assignments can have opposite parity. Worked targets provide these certificates. Exhaustive enumeration independently verifies each prompt/answer and the count of feasible assignments.

768 bilingual training rows, 384 cases, 64 groups, 192 ordered matrices, 81 exact row/column-permutation structural orbits and 21 conservative orbit-connected group components. All three labels balanced at each length. Maximum retrospective lookup accuracy using the matched nuisance feature key is exactly one third by construction, NOT measured model accuracy. The same algebraic task law is shared throughout, and some orbits recur. Use an independent private challenge with other ranks, lengths and queried subsets; do not split public rows into a purported blind benchmark.

Reproduce with `node generate.mjs /new/output.jsonl` (refuses overwrite). Public TRAIN CANDIDATE, not admitted. Choose one answer target per prompt, strip metadata, preserve group/orbit identities, and qualify real tokenizer/mask/cost via existing Exp owner. The original parity data and active experiments are unchanged. See manifest for actual checks and limitations.
