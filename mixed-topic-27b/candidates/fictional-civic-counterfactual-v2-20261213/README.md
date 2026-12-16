# Fictional evidence sufficiency v2: counter-shortcut TRAIN CANDIDATE

**Unselected public training material.** This is independently generated English/Ukrainian arithmetic about entirely imaginary committee decisions, not political facts, evaluation evidence or a preferred real policy. The original PR9 `fictional-civic-scoring-20261213` remains byte-identical and documented; **do not use it as an evidence-sufficiency score** because all its `UNKNOWN` answers have a missing A-service field. This new candidate is a corrective supplement, not a claim that more data alone improve a model.

## Controls and counts

48 semantic groups × eight variants × two languages × two irrelevant poster disclosures = **1,536 public training rows**. Answers **A/B/TIE/UNKNOWN each have 384** (192 per language). Within every group, all alternatives share the scoring weights and root scenario. Alongside ordinary known A/B and two distinct ties, the candidate includes:

* A and B **forced** by the allowed [0,20] range even when A's service or cost is absent;
* genuinely **UNKNOWN** with missing service, and separately with missing cost, where valid numeric completions reverse the comparison.

Missing **service** has label counts `{A:96, B:96, UNKNOWN:192}`. Missing **cost** has exactly the same counts. Fully known numeric fields give `{A:192, B:192, TIE:384}`. Thus the optimal predictor using only which numeric field is missing, without values, reaches **50% on these public rows**; the classes remain 25% each overall. Merely detecting a question mark cannot identify UNKNOWN reliably. The new prompts have zero exact NFKC/case/whitespace collisions with the original PR9 prompts (checked locally), but semantic overlap with that curriculum is intentional and full-corpus overlap is **not** established.

## Verification and interpretation

~~~bash
set -eu
node generate.cjs > reproduced.jsonl
cmp train-candidates.jsonl reproduced.jsonl
python3 -I -B verify.py train-candidates.jsonl
sha256sum train-candidates.jsonl
~~~

Published JSONL SHA256: `926061d231d88f2ed33321e8756931c5decc33ecd57aa24ce1df72d99014cc08`. Generated source seed `0x6e91c4b7` is committed. The **independent Python verifier** parses the rendered prompt, enumerates every permitted 0–20 value for an unspecified service/cost, checks class label and arithmetic explanation, verifies group closure, bilingual/label/missingness counts and rejects five deliberately corrupted rows. All 1,536 rows and 48 groups passed in isolated local tests. These are **synthetic data checks, not measured model competence**.

Model input must use only `prompt`. `answer` and `worked_response` are **alternative supervised target formats for the same ID**. Do not expose metadata (`variant`, `group_id`, `parameters`, `answer`, `missing kind`) as input; those fields would leak the label. Do not combine v1 and v2 as independent corpus identities without semantic grouping; keep matched counterfactual groups together during any prospective split. The public candidate itself cannot serve as blind held-out evaluation.

## Adoption owner and evaluation

Existing Exp/selected-pack owner must check legal distribution scope, source and semantic overlap, prospective private holdout exclusion, Ukrainian quality, tokenizer and target-mask behavior, matched total + assistant-target tokens, admission policy and new immutable pack identity. No original pack, label, admission state or Lab execution was changed here.

For a useful small-host ablation, compare equal-prompt/compute answer-only and worked-target versions against a baseline. Use **new private, semantically distinct groups and changed templates/number ranges**, not these public training rows. Measure four-class macro recall, within-group answer consistency under irrelevant poster changes, invariance under numerically irrelevant transformations, genuine-UNKNOWN false-confidence rate, correct A/B with incomplete data, known tie precision, latency and old-task retention. A version that only learns the original missingness cue should fail the missing-yet-decisive controls.
