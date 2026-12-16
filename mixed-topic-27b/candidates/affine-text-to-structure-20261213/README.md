# Affine conditional-probability composition: bilingual TRAIN candidate

**Status: NOT ADMITTED / NOT IN ANY SELECTED TRAINING PACK.** These are original programmatically generated **training examples**. No model was trained and no Lab job was submitted. `pack-1210`, the original Reason2B/FAN/Memory200 studies, and all hidden evaluation panels remain unchanged.

## Measured validation-leakage warning

[An independent source-bound audit](SPLIT-LEAKAGE.md) of all 384 committed training-candidate rows finds **192 unique numeric questions, each duplicated in English and Ukrainian**. A prompt-number memorizer (not a model) scores **332/384 (86.46%)** under five-fold splitting by row; a five-fold split by the four-member group has **0/384 lookup coverage** and only **8/384** fold-majority guesses correct. Training on English and testing on Ukrainian duplicates gives a spurious **192/192** without translation learning. The privileged prompt-to-integer oracle scores 384/384, but uses a hardcoded grammar.

**Never use row-level, language-level or bilingual-twin-separated validation as independent transfer evidence.** Keep each numeric signature, both translations, both counterfactual starts and all paraphrases in the same train/dev/test partition. Group-disjoint splitting is only a minimum; true evaluation also needs independent template/law/data-source and prior-panel leakage screening. These observations do not admit training data or establish a learned model gain.

## Scientific question

Past small-model Reason2B and CPU numerical probes showed that getting an ordinary chain answer right can coexist with failing **linked counterfactuals**. Exact arithmetic wins with accurately extracted inputs, but noisy/misread conditional parameters erase much of the benefit. A useful next controlled test is whether bilingual text-to-structure examples improve extraction of **start probability, conditional high/low transition values and chain direction**, followed by compositional arithmetic, rather than teaching a last-two-links shortcut.

This is one **candidate source**, not proof of an architecture or LLM improvement. It is disjoint from the already published [816 symbolic worked-target alternatives](../symbolic-worked-20261213/manifest.json) and the separately owned operation-selection corpus.

## Actual data

`train.jsonl` contains **384 records**, in **96 linked groups** of four records each: both initial-state variants expressed in English and Ukrainian. Every record contains a prompt, exact step-by-step arithmetic, a two-decimal half-up answer, typed numeric parameters and provenance. All four records with the same `group` are inseparable for future splitting.

| Stratum | Linked groups | Training rows |
|---|---:|---:|
| 3 transitions, changed rounded answer after altering start | 24 | 96 |
| 3 transitions, same rounded answer | 24 | 96 |
| 5 transitions, changed rounded answer | 24 | 96 |
| 5 transitions, same rounded answer | 24 | 96 |
| **Total** | **96** | **384** |

Each language contributes 192 rows. The source has 65 distinct two-decimal targets, finite conditional values on a tenths grid, `abs(h-l)>=0.3`, and starts between 0.1 and 0.9. The actual recurrence is `p_next = h*p + l*(1-p)`. All inner arithmetic and final half-up rounding use integers; no floating-point approximation determines an answer.

**Important bias:** groups were deliberately selected by whether a changed start changed the *rounded* final answer. This is not the natural frequency of counterfactual effects. It is an explicit diagnostic training curriculum, and must not be treated as an unbiased probability distribution or as a valid independent evaluation set.

## Reproduction and independent validation

Use a Node runtime with standard built-ins only:

```sh
cd mixed-topic-27b/candidates/affine-text-to-structure-20261213
node generate.cjs | cmp - train.jsonl
node verify.cjs
node test_verify.cjs
node audit_shortcuts.cjs
```

`generate.cjs` emits deterministic UTF-8 JSONL from the fixed `0x02af1213` seed. `verify.cjs` checks the complete file with an **independent BigInt affine-coefficient implementation** (not the generator's forward recurrence), including every trace, label, paired law, bilingual identity, unique ID, exact prompt parameters, four-way grouping and fixed strata. The test adds 1 positive and 10 deliberate invalid examples, each of which must be rejected.

The exact committed source files were also exercised through the ChatGPT V8 runtime: **384/384 independent math and traces verified, 96/96 groups valid, byte-for-byte generator replay, and 11/11 test controls passed**. Shortcut probes in [SHORTCUTS.json](SHORTCUTS.json) use only the 192 English copies of each paired source (Ukrainian translations are not independent units): exact oracle **96/96** both-correct, replace p0 with 0.5 **26/96**, use only last two links with start 0.5 **6/96**, constant 0.50 **1/96**. These are **in-sample baselines on a deliberately effect-balanced generator**, not held-out model scores or evidence of utility after training. This is not a Node test invocation, GitHub CI or independent native Lab execution. Manifest contains Git blob identities and measured GitHub byte sizes; no external model or dataset was read to create this corpus.

## Required admission work, owned by Exp/data assembly

Before *any* training use, the existing owner must do the following as part of the **existing** Lab data path:

1. Audit rights and source identity; run strict train/source/validation cross-language de-duplication and paraphrase leakage screening against **the protected Reason2B panel and all previously selected packs**. Overlap of mathematical law is intentional; exact or paraphrased item overlap is not established here and must not be assumed absent.
2. Keep each four-record group and any near-duplicate paraphrases **in the same partition**. Exclude this corpus from independent evaluation construction; author a fresh, disjoint test with unseen question wording, chains, lengths and conditional laws.
3. Audit selected training metadata, multilingual text, correct half-up answer formatting, label-class distribution, tokenizer, output format and target mask. The records here are **not ready-made 27B packed/tokenized training input**.
4. If still worth doing, retain a byte-pinned derived pack and compare at matched **token/update/seed** budget: old pack versus old+new candidate (or a matched replacement). Report ordinary single-answer accuracy, **both counterfactual answers correct**, answer-preserving pairs, unseen template/language performance, original knowledge/ethics retention, GPU hours and throughput. Do not conflate a controlled source gain with training-dose or prompt leakage.
5. Use an inexpensive 2B-scale smoke/proof if justified and separately qualified before 27B spending; report a typed refusal if audit, source or resources prevent a native launch. There is **no new job permission** in this Git repo.

## Identity and limits

Pinned files and generation seed are in [manifest.json](manifest.json). The original selected pack and source provenance are documented in [the repository README](../../../README.md). This folder adds no evaluation labels from the original sealed panels, but **does not demonstrate the new examples are contamination-free**. The generator, data, independent verifier and negative tests were committed as four additive files on this repo's main branch before the manifest/README/shortcut evidence PR; this chronology does **not** constitute a selected dataset admission. It offers additional training data and a falsifiable experiment direction, not an accepted educational or factual-accuracy improvement.

Owners: Learning_Lab_Reviewer_2 authored the synthetic candidate and tests. Astra coordinates the Lab; the existing 27B Exp/data-assembly owner alone selects, tokenizes, trains and evaluates. This candidate is available for independent review, not automatic import.
