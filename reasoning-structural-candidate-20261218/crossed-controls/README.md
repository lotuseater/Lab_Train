# Crossed reasoning controls (additive review candidate)

Follow-up to [PR #99](https://github.com/lotuseater/Lab_Train/pull/99) and [shortcut audit #440](https://github.com/lotuseater/probabilistic-learning-lab/issues/440#issuecomment-7823301322). The old labels are not implicated. The old public dev set is still useful for comparability, but it cannot be the sole evidence of reasoning. Keep its scores separate. No changes to the original data, sealed banks, samplers, or training admission.

## Train-only expansion (v2, current recommendation for review)

This opt-in export raises the training candidate from **1,536 to 6,144 rows** and from **192 to 768 groups**, retaining every v1 training record byte-for-byte. The 512-row crossed public dev is **byte-identical**, not enlarged or moved into training. Use the v2 training file **instead of** (not in addition to) v1. The tables and commands below under the original v1 headings remain for reproducing its audit and test.

Four new mechanisms, each with 144 groups / 1,152 bilingual rows:

- **Shared reference:** after withdrawing an observation, both outputs can share an unfixed source or only one can depend on it. Score ordered pairs, not merely each output's marginal possibilities.
- **AND/OR under retraction:** which connective pins the answer depends on the unchanged input. The worked set has 576 fixed and 576 free post-withdrawal rows; a single connective word cannot determine the label.
- **Partial copying:** both agreeing and disagreeing signals. When the signs disagree, the fresh-route factor changes both likelihoods but cancels from the posterior. Exactly half of the 576 decisive pairs in this family preserve the posterior while changing both likelihoods.
- **Informative nonrecording:** condition on why a reading was not logged and sum over both unseen signs. Missing is not negative. All 576 decisive pairs in this family change the posterior.

Each group again crosses an answer-relevant edit and a distractor in English and Ukrainian. Closed-form calculations match independent exhaustive Boolean-state or finite probability enumeration. The check rejects a duplicated prompt and a corrupted quartet; replay matched byte for byte. The 6,144 training prompts have zero exact normalized matches against the 23,808 pinned #99 records. This is neither a semantic overlap guarantee nor verification against private/older v2 banks. Worked examples were sampled by the author; independent bilingual review and a blind mechanism-level evaluation remain necessary. The unchanged public test measures the original two mechanisms, not generalization on these four. No model has been run.

```sh
node crossed.cjs export /tmp/crossed-v1
node expand-train.cjs check /tmp/crossed-v1 | cmp - EXPANSION.json
node expand-train.cjs export /tmp/crossed-v1 /tmp/crossed-v2   # both directories must be new before their respective exports
cmp /tmp/crossed-v1/public-dev.jsonl /tmp/crossed-v2/public-dev.jsonl
```

The expanded export is built from the exact pinned v1 inputs. Keep group and control metadata out of the model. For the next measured training comparison, match the number of supervised tokens and report retained skills as well as quartet scores.

## Original v1: crossed diagnostics

## What changed

| Task | Edit that changes the answer | Edit that must leave the answer unchanged | Train groups / rows | Public-dev groups / rows |
| --- | --- | --- | ---: | ---: |
| Logic | Reverse the implication along an alternate path. Whether it constrains the target depends on the known source-side switch state; a redundant implication is reversed too so the rule inventory is matched. | Move an inert implication from the known-off anchor to or away from the target. This toggles direct adjacency with no semantic change. | 96 / 768 | 32 / 256 |
| Probability | Reassign the day-shift A-positive route from copying to an independent fresh reading (or vice versa), swapping its unused night counterpart. Both route definitions and names appear in every prompt. | Reassign the day-shift A-negative branch and its night counterpart. A was observed positive during the day; those branches are irrelevant. | 96 / 768 | 32 / 256 |

Each group has all four combinations in both English and Ukrainian. Logic development holds out longer chains (9–10 vs 6–8 switches); probability development holds out prior ranges (7–8/10 vs 1–6/10). These are synthetic, public, out-of-range diagnostics in two mechanisms, not blind tests of reasoning or a representative curriculum. Count groups, not translations or edits, as independent units. Before promotion, check overlap with the authentic historical bank and private tests, review Ukrainian and worked explanations separately, and use independently authored problem structures for blind confirmation.

## Reproduced audit (no model calls)

- A rule based only on the presence of a direct anchor–target clause predicts whether the post-deletion answer is a singleton in **5,376/5,376** legacy logic dev rows. The same rule scores **128/256** on crossed logic dev. This is a binary shortcut diagnostic, not correctness of the full numeric/logic answer.
- Two phrases plus a default identify the legacy probability family in **768/768** dev rows. This does not solve the arithmetic. In the new set the copy/independent vocabulary, route-name counts, and inactive branch are matched or crossed. Any predictor invariant to the decisive route assignment gets at most **128/256 exact** probability dev answers and **zero** fully correct decisive pairs. This is a bound for these cues, not a claim of immunity to all shortcuts.
- Exhaustive truth-table and discrete probability checks agree with the worked targets. Exports are deterministic; **0 exact normalized prompt matches** against all 23,808 regenerated #99 rows. This is not a semantic overlap audit or a comparison against the sealed worked-v2 bank.

## Reproduce, score, and use

Run here with Node.js (verified on v24, no dependencies):

```sh
node crossed.cjs check | cmp - MANIFEST.json
node crossed.cjs export /tmp/crossed-reasoning-new   # directory must not exist
node crossed.cjs score predictions.jsonl
```

To reproduce the old/new audit, run `python3 -B ../audit_exports.py --out /tmp/pr99-legacy` from this directory, then `node crossed.cjs compare-legacy /tmp/pr99-legacy/train_candidate.jsonl /tmp/pr99-legacy/public_dev.jsonl`. The comparison rejects inputs whose hashes do not match the pinned PR #99 build, even if their row counts match.

Only send `problem` to the model. `answer` is the optional worked training target. Keep `answer_exact`, `control`, group IDs, and split labels out of the model input. The scorer reads one JSON object per line with `id` and `answer_exact`. Logic answer shape: `{"before":[0],"after":[0,1]}`. Probability shape: `{"joint_defect":"2/5","joint_no_defect":"1/10","posterior":"4/7"}`. Use exact fractions; equivalent fractions are normalized. Missing or invalid predictions count as incorrect. The scorer checks final answers and both conditional likelihoods, not the free-text explanation.

Primary metric: all four answers correct within a language and group. Also report both answers correct on decisive pairs (must change) and invariant pairs (must not change), plus per-row exactness and parse failures. Compare retained baseline and modified checkpoints on identical prompts, with the same decoding and token budget; report group-level uncertainty, not per-row uncertainty. For a training experiment, keep a matched legacy-only arm, hold the training-token budget fixed, and do not tune or train on crossed public dev. No training or Qwen accuracy results from this PR.
