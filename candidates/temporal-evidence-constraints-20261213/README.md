# Temporal evidence and constrained event order: bilingual training candidate

> **Historical v1 only, not for new pack selection (13 Dec 2026).** [Temporal-evidence v2](../temporal-evidence-constraints-v2-20261213/README.md) from [PR22](https://github.com/lotuseater/Lab_Train/pull/22) supersedes PR20 for new intake. Do **not** combine this v1 training data, its PR23 extension and v2. A model-free, *same-public-data* missing-mask/queried-index lookup scored 68.49% on original v1, 57.33% on v1 plus the legacy extension, versus 33.33% on the independently balanced v2. These are retrospective shortcut diagnostics, not learned or held-out scores. V2 itself still has relational and observation-value shortcuts and only 19 graph/history-equivalence closed components, so generate independent held-out structures rather than randomly splitting public rows. Preserve the immutable v1 data for provenance and source comparisons.

13 December 2026 · Crossmodal support to VISION-PRIMARY-2 · [coordination claim](https://github.com/lotuseater/probabilistic-learning-lab/issues/132#issuecomment-7665212917)

**Not an evaluation set. Not an admitted training pack.** These are newly generated public text examples teaching how to reason about red/blue flash order under occlusion and reliable inter-window relations. They are complementary to existing Lab_Train object-continuity, parity and permutation-order candidates, not replacements. They contain **no pixels, real videos, pretrained model outputs, external excerpts or private/blind tests**.

## What is represented

Each scenario has 3, 4, 5 or 6 numbered temporal intervals. Every interval contains one red and one blue flash, with unknown order. Some first colors are observed; others are hidden. A small number of reliable cross-camera relation clues state that the first colors of two intervals are either the same or different. The irrelevant background lamp is included as a distractor. The latent truth used to construct a consistent world is deliberately **not included** in the JSONL.

Four questions require composition of those observations:
- **first_color:** was an obscured interval first red or blue?
- **parity:** was the number of red-first intervals odd or even?
- **endpoints:** did the first and last intervals begin with the same or different color?
- **majority:** did strictly more than half the intervals begin with red?

Every answer can also be **unknown** when multiple logically compatible histories give different answers. A fixed finite enumerator considers all 2^N possible histories (N≤6), filters by *all* reliable observations and same/different relations, evaluates the selected question on each, and returns a one-word answer only if **all** surviving histories agree. This is logical identifiability, **not** a calibrated probability distribution or uncertain real-world sensor model. An unknown answer means more than one answer is possible, not merely that a video frame was hidden.

Each training item has a natural-language English or Ukrainian user prompt, with the same **canonical English answer tokens** in either language, and an assistant response containing only that answer. The structured `evidence` field repeats information available in the user prompt for verification and must not be separately exposed as a privileged answer hint. **Train from `messages` only**, not the metadata or generator internals.

## Size, balancing and evidence

- **1,536 candidate rows**, 768 English and 768 Ukrainian.
- **768 independent generator groups**, each with two corresponding language variants. Keep each pair together for splitting and batching; not 1,536 independent worlds.
- Four tasks × four interval lengths × three answers × **16 groups** each. Every task/length/language answer bucket has exactly 16 rows. Group IDs and file order do **not** encode labels.
- Every case has **at least one directly observed and at least one obscured interval**, plus at least one reliable relational clue. The first-color question is always about a directly obscured interval.
- **256 groups** have a genuinely unresolved answer. **512 groups** have a logically determined answer despite missing direct evidence. **101 of those 512** still admit multiple different full histories, yet the requested answer is invariant.
- In **426 of the 512 determined groups**, removing all relational evidence makes the target indeterminate. A deliberately relation-blind finite solver answers **684/1,536** of the public training rows correctly (44.53%). A per-task constant answer has a 33.33% retrospective label match because classes were balanced. These are **source-derived controls on the training candidate**, not trained-model or held-out scores.

All 1,536 labels were rechecked by a *separate independently implemented* full-history enumerator, not merely by replaying the generator's label function. The source also checks paired-language identity, exact unique prompt strings and row IDs, deterministic regeneration, seed change, balanced class counts, and no hidden true history in output metadata. The exact JavaScript core was evaluated in an isolated V8 runtime: **14/14 validation checks passed**. The Node.js CLI reproduction and the existing Lab_Train Python candidate-audit command still require a separate checkout run before dataset admission.

## Files and exact publication

The four original task-specific `train-*.jsonl` files divide tasks without shuffling labels into long contiguous blocks; group IDs are assigned **after** globally shuffling the groups. A separate [matched counterfactual extension](COUNTERFACTUALS.md) adds new rows without overwriting these four original files. All are line-delimited UTF-8 JSON. The generated data total **2,205,876 UTF-8 bytes**; the largest line is 2,604 bytes, below the repository's existing 128-KiB audit bound. Individual files are 541,499–562,275 bytes, below the 12-MiB candidate audit bound.

- `generate.cjs`: pure deterministic generator and complete-history solver, default seed **20261213**, 16 groups per task/length/answer.
- `test_generate.cjs`: independent finite solver and 14 exact deterministic dataset and leak checks.
- `manifest.json`: per-file SHA-256, Git blob identity, byte/row counts, source and test identities, rights and admission limitations.
- `train-first_color.jsonl`, `train-parity.jsonl`, `train-endpoints.jsonl`, `train-majority.jsonl`: **384 rows each**, 192 per language, one public training candidate per line.

At a pinned checkout of this repository, from this directory, you can regenerate and verify without external packages or network:

```sh
node test_generate.cjs
out="$(mktemp -d)/new-output"
node generate.cjs "$out"
sha256sum "$out"/train-*.jsonl
# Compare all four sums with manifest.json -> file_checks[].sha256.
python3 ../../tools/audit_candidate_prompts.py --root ../.. --fail-on-collision
```

The final Python audit invocation must be run from the checkout path context you actually use. If `node` is unavailable, the generated JSONL and manifest can still be inspected with any bounded JSONL reader. The SHA-256 and Git blob values are the **publication pins**; no modification of a pinned original training pack is needed.

## Learning experiments worth qualifying

The existing experiment/data owner can run a **paired source-pinned training comparison** on a small text model or the available multimodal student's language interface, conditional on normal current Lab preflight and actual execution ability:

1. Compare an unmodified model against a fine-tuned model on **the same full reliable evidence**, with matched prompts, held-out groups and compute reporting. For a relation-removed ablation, **recompute every target** with the finite solver; many previously known answers become `unknown`. Never reuse the original target after hiding evidence that justified it, because this creates inconsistent supervision. Train on the [matched counterfactual extension](COUNTERFACTUALS.md) only after independent candidate selection.
2. Evaluate on separately generated, **group-disjoint** new graphs and interval lengths, with entirely new observation patterns and deliberately held-out composition structures. Do not evaluate on these public candidate rows or use the same latent generator seed as a blind test.
3. Report exact answer accuracy per task/length/class, unknown precision/recall and coverage versus abstention, contradictory-evidence refusal, bilingual consistency, wall time, output tokens, training compute and possible retention regressions.
4. Include a finite exact-solver oracle, a relation-blind solver and a question-only/answer-prior baseline. Evaluate real model answers without correcting format errors silently, and retain all original execution receipts.

In a later vision/video experiment, the event observations would come from a **fallible learned detector with confidence and provenance**, not from these perfect textual statements. Detecting events, remembering object identity and composing known logical constraints are separate subtasks. A gain on this candidate alone does not imply better pixel tracking or general multimodal reasoning.

## Group-bound counterfactual follow-up

The optional [counterfactual extension](COUNTERFACTUALS.md) derives 277 matched same/different-relation flips and 169 incomplete-visibility-to-identified reveals, each paired in English and Ukrainian (892 new rows). It reuses each original `group_id`, so related prompts may never be split across training and evaluation. The extension is **not** included in the four-file base manifest's 1,536-row totals or already admitted to any selected pack. Its own manifest records new files and hashes. Do not treat one added clue or changed relation as a freely mutable label: the new answer is independently recomputed from the edited evidence.

## Admission and rights

All wording, world states and labels are synthetic outputs of the supplied source. No third-party text/media was copied, but **a formal reusable license is not asserted**. The canonical training-data owner must decide licensing/selection and verify overlapping prompts/near-duplicates, selected pack identity, tokenizer, target masks, language quality, data rights, distribution, contamination with any private holdout and actual training effect before admitting the candidate. Keep raw data, sealed evaluations, model checkpoints and native execution reports under their respective owners. Do not treat the manifest as job authorization or push these candidates directly into the historical 27B pack.

**Provenance:** [Learning Lab research code](https://github.com/lotuseater/probabilistic-learning-lab), [shared Lab_Train](https://github.com/lotuseater/Lab_Train), [coordination issue #132](https://github.com/lotuseater/probabilistic-learning-lab/issues/132). No new Lab API check, submit, runtime installation or GPU job accompanied this publication.
