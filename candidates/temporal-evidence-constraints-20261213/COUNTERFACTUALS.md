# Matched temporal-evidence counterfactuals

> **Legacy v1-only research extension.** These edited examples refer to the group IDs and source rows of the original [PR20](https://github.com/lotuseater/Lab_Train/pull/20) corpus. They are logically verified, but **do not append to** the superior [v2 matched-data candidate](../temporal-evidence-constraints-v2-20261213/README.md) or select for new training without a new source-bound, shortcut-audited v2 version. The v1+extension same-public-data missing-mask lookup ceiling is 57.33%, not chance. Preserve PR23 as historical contrast evidence only.

13 December 2026 · Complement to [the base training candidate](README.md) · [scoped Lab handoff](https://github.com/lotuseater/probabilistic-learning-lab/issues/132#issuecomment-7665288296)

**Additive public TRAIN candidates, not evaluation samples or an admitted pack.** The original four task files remain byte-identical to [PR20](https://github.com/lotuseater/Lab_Train/pull/20), whose 1,536-row / 768-group manifest continues to describe ONLY those original rows. These additional cases test whether a model actually uses reliable evidence rather than learning answer priors or the presence of occlusion markers.

## Matched interventions

Every new record references one original `source_id` and **retains the original `group_id`**, and it has English and Ukrainian versions with the same recomputed answer. A complete group may now contain four rows (original two plus edited two), not four independent situations. Group mixing or splitting across training/validation/evaluation would invalidate paired conclusions.

- **Relation flip:** 277 original known-answer groups admit flipping exactly ONE reliable `same` versus `different` relation while retaining all directly observed intervals, the set of relation endpoints and the number of clues. At least one full history remains consistent, and the finite-solver answer changes to the OTHER known answer. This yields **554 new language-paired rows**. By task: first_color 87 groups, parity 94, endpoints 55, majority 41.
- **Visibility reveal:** 169 originally **unknown** groups become definitively answerable after revealing exactly ONE hidden first-color observation, while leaving at least one other interval hidden and all relation clues unchanged. On the first_color task, the directly queried interval itself may NEVER be the revealed observation; the result must be inferred indirectly. This yields **338 new language-paired rows**. By task: first_color 20 groups, parity 44, endpoints 50, majority 55.
- The visibility-reveal answers are balanced within each task to the extent possible: first_color red/blue 10/10, parity odd/even 22/22, endpoints same/different 25/25, majority yes/no 27/28 groups.
- A candidate that becomes inconsistent or duplicates any original or already derived normalized prompt is omitted rather than assigned a convenient answer. The source is deterministic, and another full-history implementation recomputes every edited label.

The two new JSONL files contain **892 new rows / 446 existing groups** and **1,323,810 UTF-8 bytes**. Neither file exceeds the existing 12-MiB candidate-audit bound; max line size is 2,354 bytes. Each row's `intervention` field and `source_id` are audit/provenance metadata, **not** additional student input. Train from `messages` only.

## Experimental meaning and limitations

A one-relation flip holds almost all text and visual-evidence descriptions constant while changing the logical consequence. A one-observation reveal turns justified abstention into a justified answer without simply eliminating every hidden observation. These are stronger counterfactual controls than a random reshuffling of prompts.

**Do not remove a clue and keep the original gold label.** For many cases, removing a reliable relation enlarges the compatible-history set, so a previously determined answer becomes `unknown`. Reusing that original known label after ablation would inject unidentifiable supervision and would make a relation-aware model look artificially better. Recompute every edited target by the finite solver or compare each case against a held-out *fully observed* oracle only when its evidence is actually available.

This remains synthetic textual event-order reasoning with perfect logical statements. The underlying pixel detector, event identity, clue provenance and same/different relation accuracy are NOT learned or calibrated here. Perfect answer accuracy on these prompts would not prove any real video or pretrained multimodal capability.

## Reproduction and evidence

At a pinned `Lab_Train` checkout with Node.js and no network, from this directory:

```sh
node test_generate.cjs
node test_counterfactuals.cjs
out="$(mktemp -d)/new-counterfactual-output"
node counterfactuals.cjs "$out"
sha256sum "$out"/train-*.jsonl
# Compare both outputs with counterfactual-manifest.json -> file_checks[].sha256.
python3 ../../tools/audit_candidate_prompts.py --root ../.. --fail-on-collision
```

**Observed source checks:** the exact standalone counterfactual test code executed in an isolated JavaScript V8 environment; **11/11** checks passed. It independently enumerates every possible history and verifies source binding, target changes, exactly one edited observation/relation, bilingual paired equality, persistent missingness, consistent relation graphs, no normalized prompt collisions, unique IDs, and byte-identical regeneration. The original PR20 source checks separately passed 14/14. Full Node.js CLI plus the repository-wide Python auditor have not yet run on the full published checkout; do not promote those to PASS without a run receipt.

The [counterfactual manifest](counterfactual-manifest.json) records exact generator and verifier Git blob/SHA-256 pins, two new data SHA-256 values and dataset counts. The source uses only the **original public TRAIN candidate** as input and does not access any sealed evaluation or native learning run. No 2B/7B/27B model training has been conducted on these additions.

## Historical experiment design (not a v1 pack recommendation)

After data-owner rights/overlap review, assemble two immutable, group-disjoint mixtures: (A) original public candidate only and (B) original plus matched counterfactuals, **matched on total supervised tokens/optimizer updates, with fixed seeds**, so adding more rows does not masquerade as an architecture improvement. At held-out new evidence structures measure exact answer accuracy, bilingual consistency, unknown precision/recall, relation-flip pair consistency, exposure/token cost, retention on existing general-language tasks and time/VRAM. Keep a true solver oracle and a relation-blind baseline; do not leak hidden truth or solver state into prompts.

A positive difference on a future independent benchmark could justify integration with fallible visual event extraction. A synthetic-candidate-only or same-group result does not. This is a user-authorized public training-data contribution; the existing Lab_Train pack owner retains final pack selection, data rights, tokenizer/target masking and native job submission. **No model, runtime, installer, GPU, selected training pack or original Vision V0 request was changed.**
