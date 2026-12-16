# Affine bilingual candidate: row-split and translation leakage audit

**13 December 2026. TRAIN-CANDIDATE DATA ONLY. NOT AN ADMITTED DATASET OR A HELD-OUT MODEL EVALUATION.**

This checks the original [384-row candidate](train.jsonl), data Git blob `7144c042af86347a5b77c9c43ea70cbb4eda1962`, and exposes a potentially severe model-selection trap. The source generator intentionally renders each numerical example in **both English and Ukrainian**, with two different starting states in one semantic `group`. Exactly **192 unique numeric inputs** occur twice each, once per language. All 96 four-record groups contain both initial-state variants and both translations.

## Actual deterministic result

We executed [audit_group_leakage.cjs](audit_group_leakage.cjs) on the exact committed JSONL, after complete independent validation with `verify.cjs`.

The audit constructs a key from the **prompt text only**: initial probability and every numbered `h,l` transition line. It ignores the row's hidden numeric `parameters`, `group`, `contrast`, `answer`, `id` and original trace for prediction. It memorizes key→answer from training rows. For an unseen key it predicts the most frequent **training-fold** answer, with deterministic tie-breaking. Five folds are assigned by FNV-1a32(ID) mod 5 (row split) or FNV-1a32(group) mod 5 (group split). The source/algorithm is entirely visible and reproducible.

| Diagnostic, counting exact row answers | Lookup covered | Correct | Interpretation |
| --- | ---: | ---: | --- |
| Five-fold by **individual row ID** | **332/384 (86.46%)** | **332/384 (86.46%)** | The EN/UK translation twin leaks the answer for most held rows |
| Five-fold by linked **group ID** | **0/384 (0%)** | **8/384 (2.08%)** | No lookup key is shared; the 8 hits are just the fold-majority fallback |
| **All EN train → all UK test** | **192/192** | **192/192** | A spurious 100% cross-language score requires zero language learning |
| Privileged exact grammar-and-integer arithmetic | Not a learned lookup | **384/384** | The mathematical task is solvable when a parser is given the grammar |

The two test partitions are **not automatically suitable future evaluation sets**: they reuse the same synthetic grammar, law and source family. The source deliberately samples equal numbers of pairs where changing initial probability does or does not change the rounded answer. Its distribution therefore differs from unconstrained real inputs. No uncertainty bounds for an LLM population can be inferred from these deterministic counts.

### What the controls actually establish

- The source corpus has **96 four-row groups**, 192 distinct numeric prompt signatures and exactly two matching language copies per signature. Within each group both start variants share all transition parameters; no numerical label disagreement across translations was found.
- A row-random split can produce high validation accuracy even if a model never calculates a transition, because it can memorize numeric items across languages. The 86.46% figure is for one fixed hash partition, not a model or statistical claim about arbitrary random folds.
- The most important fix is **partition custody**: keep each four-row `group`, both translations, both initial-state counterfactual variants, and any additional prompt paraphrases in the same train/dev/test partition. Also require no reused numerical signatures or near-duplicates across partitions. A group-heldout partition is necessary but not sufficient for genuine unseen linguistic and compositional generalization.
- The exact prompt-only oracle reconstructs the recurrence `p_next=h*p+l*(1-p)` with BigInt from the visible numbers. Its 384/384 confirms arithmetic and parsing consistency under a **hard-coded privileged source grammar**, not ability to learn language extraction or transfer to new laws.

### Validation and durable evidence

1. [LEAKAGE-AUDIT.json](LEAKAGE-AUDIT.json) stores every count and the exact source hash identities, with no raw prompts or answer text.
2. `audit_group_leakage.cjs` independently extracts the prompt's numeric signature; `verify.cjs` first rejects any altered training answers, traces, pairs, splits or IDs.
3. [test_group_leakage.cjs](test_group_leakage.cjs) verifies the positive counts, exact prompt-only grammar, non-leakage under linked-group folds, and **negative controls** for incomplete rows, broken groups, changed prompts, invalid splits, missing verifier and malformed values. **16/16 isolated V8 controls passed** against exact GitHub file blobs.
4. The original `train.jsonl`, `generate.cjs`, `verify.cjs`, `test_verify.cjs` and SHORTCUTS source/data bytes remain unchanged. No Node full-project test, native LLM run, training benchmark or secret evaluation data access occurred.

Reproduce in a Node checkout of this precise source revision:

```bash
cd mixed-topic-27b/candidates/affine-text-to-structure-20261213
node verify.cjs
node test_group_leakage.cjs
node audit_group_leakage.cjs > /tmp/affine-group-audit.json
```

(The output path is user-controlled, outside the repository; never overwrite an authoritative manifest just by running a diagnostic.)

### Decision and owner action

**Do not report ordinary row-split or translation-split accuracy as mathematical reasoning or multilingual transfer.** Keep this dataset available for training, but require the existing Exp/data owner to freeze group-disjoint, source-disjoint, appropriately paraphrase-screened validation before selecting or packaging it. Compare the label-memorizing shortcut to an exact parse-and-compute oracle, a learned extractor with an exact combiner, and a matched learned combiner/host-only control, using complete changed-answer and answer-preserving pair metrics. Include genuinely unseen templates, different transition roles and depths, independent data sources, target masks, training budget and knowledge/ethics retention.

This is a source-only data-quality diagnosis, not a reason to erase the candidate or add a new launch/approval gate. It does **not** repair the independent audit-publication/mirror blocker for already submitted Memory200/FAN/S5 experiments. No train pack, evaluation seal, policy or job was modified.
