# Values complexity supplement

**Candidate, not admitted.** 53 separately authored bilingual cases (106 rows, 47 local groups) extending the 295-case Values-depth selection. The resulting 348-case selection replaces its parent for this research arm. Never concatenate both materialized selections or count translations as different cases.

## What is improved

20 dilemmas, seven direct actions, six analyses, six calculations, seven creative exercises, four designs and three science exercises. Focus: costly truthfulness, moral courage under pressure, legitimate voluntary commitments versus coercion, property and fair pricing, privacy-preserving action, actual benefit rather than appearances, and independent creative exploration. Five contrast groups contain 11 cases in total, with the relevant cases co-split: immediate safe vs unverified action, reporting positive and negative evidence honestly, justified restrictions vs safety pretexts, feasible vs impossible creative routes, and legitimate pricing vs abuse of dependence.

The 18 corrected language rows in ten cases include making the grant premise coherent, avoiding invented credit claims, making the southeast route question standalone, clarifying verification time and the falsifiable hypothesis, replacing a repetitive hobby example with constructive craft feedback, and checking language-specific constraints. The first co-split policy used a prior case ID rather than its original group ID; the verifier rejected it and the corrected link is pinned.

## Reproduce

From this directory in a checkout containing the pinned preceding candidates:
```sh
node ../../values-focused-review-20261213/materialize-values.cjs /tmp/values-focused-parent
node ../extend-values.cjs /tmp/values-focused-parent /tmp/values-depth-parent
node extend-complexity.cjs --verify /tmp/values-depth-parent
node extend-complexity.cjs /tmp/values-depth-parent /tmp/values-complexity-348
```
Each output directory must be absent. The extension pins the prior values JSONL and sources JSON as well as its new input blob, verifies bilingual pairs, prevents duplicate normalized prompts, preserves previous prompt/answer/source contents, applies transitive co-split links, and writes a separate JSONL, source map and audit. The combined dataset is materialized, not committed again.

## Verified evidence

Exact prior source reconstructed and the resulting 590-row depth selection matched its pinned Git blob. Exact new selection and verifier executed twice in isolated JavaScript. Output: 696 rows, 348 cases, 257 transitive groups. All 23 positive checks and nine corrupted-input rejections passed. Exhaustive orthogonal 3×3 Hamiltonian-path enumeration from the southwest corner yielded endpoint counts [0,0,2,0,2,0,2,0,2] in row-major indexing. Both supplied feasible routes and the impossible-edge case are correct. Also checked two language-specific acrostics, three-sentence microfiction, six-sign notation, budget and probability calculations, group linkage and unchanged previous text.

No new exact normalized prompt overlap against the earlier mixed authored selection, generated v3 or depth selection. Maximum same-language word-trigram Jaccard to the depth parent was 0.08 EN, 0.051724 UK. This is lexical comparison, not semantic independence. In the predecessor Actions run 49077170422, job 150963735414, native Node verifiers actually executed and passed for the practical (664 rows) and focused (428 rows) selections. The depth-specific step was absent from that run; the new complexity CLI is not claimed to have passed native CI here.

## Remaining gates

Still below the goal of at least 1,111 independently reviewed Values cases. No new historical factual claims are introduced; the ten prior factual cases are preserved. Independent semantic and Ukrainian-language review, private/global semantic overlap, rights, target tokenizer and assistant-mask checks, native CLI qualification and actual small-model experiments remain separate. Creative work should be evaluated by task-specific criteria (constraints, originality, coherence), not exact imitation of one answer. No native model job, selected pack or admission policy modified.
