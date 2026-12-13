# Fictional civic evidence scoring: bilingual TRAIN CANDIDATE

**Not admitted to training.** This is original deterministic, fictional material, not a source of current political facts, real policy advice or blind evaluation. Existing selected pack-1210 and its source identities are unchanged.

## What it teaches

Given two entirely hypothetical proposals and an explicitly declared numeric scoring rule, decide which has the higher score: A, B, TIE, or UNKNOWN when missing information makes a unique answer impossible. The task targets explicit-criterion reasoning, counterfactual sensitivity, multilingual instruction following and calibrated uncertainty. It does **not** establish general civic/political literacy or objective policy preferences.

The generated file has 1,536 rows in 96 groups. Each group crosses four responses, two irrelevant poster-disclosure states and English/Ukrainian versions (8 rows per language). All four answers have exactly 384 rows overall and 192 per language. A missing unscored poster value appears in every answer class, so generic "not reported" is not a valid UNKNOWN shortcut. Groups are deliberately constructed so using service counts alone is often wrong.

## Reproduce and verify

With Node 22+ and Python 3 standard library, in this directory:

~~~bash
set -eu
node generate.cjs > regenerated.jsonl
cmp train-candidates.jsonl regenerated.jsonl
python3 verify.py train-candidates.jsonl
sha256sum train-candidates.jsonl
~~~

Expected JSONL SHA256: **9f755b30b001ec172def13012e3b6aef685e836caa98aa2b9c8b7a85726f2826**.

The independent Python verifier parses the **rendered prompts**, enumerates every permitted value of missing service, checks arithmetic and worked targets, validates group boundaries and balance, and rejects four deliberately corrupted fixtures. Observed on the 1,536 public training rows: constant-class baseline 25%; a "larger service wins, or UNKNOWN if unreported" shortcut 768/1536 (50%). Neither number is held-out or model performance.

The row fields include prompt, answer, response, group_id, lang, variant and structured parameters. Use only the prompt for model input. Answer and response are two **alternative** target formats for exactly the same question identities; do not count them as separate training records. Metadata fields are for provenance/verification, not extra model inputs.

## Before any actual training

The existing Exp/corpus owner must verify data rights, selected-corpus and private-evaluation semantic overlap, translation quality, relevant-group equivalence, target tokenizer, assistant masking, exposure weights and an immutable new pack. Keep complete bilingual counterfactual groups together, but do not assume group_id alone prevents semantic leakage. The public data can never be used as blind confirmation. Repository-wide license is not declared; original examples contain no imported third-party text, and outbound license must be selected by the owner.

Suggested measured ablation: baseline vs equal-exposure answer-only vs equal-exposure worked-response, matched for unique prompts and supervised token/compute budget, with the existing non-civic retention panel unchanged. On **fresh private groups with different numbers/templates**, report balanced four-class accuracy and per-class recall, group-level counterfactual consistency, wrong-confident assertions on UNKNOWN, arithmetic exactness and cost. This is a proposed experiment only: no new training job or model benefit is claimed.
