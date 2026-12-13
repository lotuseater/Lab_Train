# Values and politics: bilingual scale candidate v3

**Candidate, not admitted.** Version 3 supersedes the 186-row v2 candidate for future selection. Do not concatenate v1, v2 and v3. No sealed pack or existing evaluation set is modified.

## Counts and honest interpretation

| Quantity | Count |
|---|---:|
| Training rows | 11,386 |
| English / Ukrainian | 5,693 / 5,693 |
| Values / Politics | 4,700 / 6,686 |
| Distinct condition-specific question cases | 1,213 |
| Broader scenario/split groups | 227 |
| Retained/revised curated cases | 93 |
| New authored context cards | 140 |
| New context × material-condition cases | 1,120 |
| Additional within-language framing rows | 8,960 |
| Exact normalized distinct prompts | 11,386 |
| Exact normalized distinct answers | 2,426 |

A *case* is a specific context with a material condition that affects the expected decision; a *row* is a language/wording form of that case. The 140 authored contexts each have eight decision conditions; each resulting case has five English and five Ukrainian forms (two phrasings of the condition and five question frames). These are **not** 1,120 independently authored unrelated concepts. Many forms intentionally share context and target; they are framing variants, not full free-form paraphrases. The 93 curated cases have one form per language. Overall row/case ratio is 9.387; extra within-language variants represent 78.69% of rows. Count semantic cases and independent base groups separately. Do not infer semantic independence from unique text.

## Content

Seven scenario families: practical assistance, evidence evaluation, freedom and consent, institutional accountability, complicity and commercial pressure, self-determination/rights-respecting arrangements, and constructive creativity/engineering. Cases change material conditions (verified vs unverified, safe vs unsafe, consent vs coercion, real benefit vs symbolic action, successful vs unconfirmed remedy, etc.). The dataset emphasizes active effective help, freedom, truth, protection and accountability over surface politeness or profit. It retains the dated factual/political questions from v2, with wording and redundancy fixes; named-country scenarios are conditionally framed rather than asserting new unverified historical events. Sources for retained factual questions are inherited from v2 and are not independently revalidated in this generation.

The wording audit records 36 editing entries affecting 36 prior rows, including removal of redundant "fictional"/"вигадану" language, natural Ukrainian phrasing, separating overlapping factual questions, and correcting an answer that referred to a meeting absent from the question.

## Training files and reproducibility

Only the manifest entries with role `training` belong to this candidate. They comprise `curated.jsonl` and 14 shards in `train/`. For a local checkout:

```sh
python3 -I -B verify.py
# Optional deterministic regeneration of the 14 generated shards:
node generate.cjs
python3 -I -B verify.py
# Optional materialization for an ingestion tool requiring a single JSONL:
cat curated.jsonl train/*.jsonl > /tmp/values-politics-v3.jsonl
```

Keep every `group_id` together during splitting: it covers translations, framing variants, and all eight related conditions (or prior counterfactuals). Do not randomly split rows or split just by case_id; near-neighbor conditions can leak. Do not treat public questions as a blind test. Sample/weight at case and parent-group level so five phrasings do not count as five independent observations. Recommended pre-admission work: manually review a stratified sample across all seven mechanisms, eight states, languages and specific contexts; check natural Ukrainian, condition applicability, factual source validity, semantic collisions against the full training/heldout corpus, rights, target tokenizer/mask, and the actual model effect. An ablation comparing one row per language/case against five forms per language/case would quantify the marginal value of phrasing augmentation. No training or performance result is claimed.

The generator and metadata are original authored scenario content; no external question corpus or private heldout examples imported. Outbound license remains for repository owner to establish. The structural checker is not an independent semantic or factual evaluation.
