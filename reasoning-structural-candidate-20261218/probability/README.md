# Worked probability with evidence provenance · candidate v1

The existing reasoning-worked-v2 pack includes 2,500 Bayes training rows but its README does not establish coverage for deciding whether two positive records came from one sensor or two independent sensors. These original synthetic problems exercise that distinction and both prediction and diagnosis, not merely translation or numerical scaling. They are not a claim of statistical independence across examples and are not a broad logic curriculum.

Each of **160 distinct prior/sensitivity/false-positive tuples** has two matched source graphs (exact copy vs. conditionally independent sensors), a predictive question and a posterior question, English and Ukrainian versions, and two premise orders. The twin graphs have the same displayed probabilities. Counting records instead of independent measurements changes both answers, in opposite directions. This provides 2,560 unique prompts across 320 instantiated graph cases, but only two graph structures. There are 2,304 training-candidate rows (1,152 per language, 144 groups) and 256 public-development rows (128 per language, 16 groups). Group percentages must not count translations, order variants, or twins as independent observations. The numeric holdout reserves entire prior/sensitivity combinations; all related rows stay together. Public development has the same two graph structures; it is not a private or structure-held-out benchmark. No zero-probability evidence is sampled.

## Build and verify

Run from this directory with Python 3, standard library only:

```sh
python3 verify.py
python3 generate.py > /tmp/provenance-worked-v1.jsonl
sha256sum /tmp/provenance-worked-v1.jsonl
```

Expected UTF-8 JSONL SHA-256: `1c9db4fc4e9bf80432d57bf305b5fa0af86d2e1c5298b2715027748baa49a259`. Field `problem` is the user prompt; `answer` is the worked target; `answer_exact` is machine-only and must not be given to the model. Generation checks the analytical fraction against a separate, exhaustive enumeration of 1,000 equally probable sample points for each group/graph. Verification tests unique prompts and IDs, split integrity, bilingual invariance, the direction of both twin contrasts, counts and digest.

Source: original deterministic synthetic Lab candidate; no external corpus or model outputs imported. Keep public-development rows out of training. This additive candidate does not change the sealed 27B pack, its sampler, or another dataset. Before a specialist trial, check overlap against existing Bayes rows and private tests, inspect bilingual samples, and measure answer-token exposure using the exact intended tokenizer and masking. For a matched-dose comparison, compare a fixed baseline with a replacement arm at the same supervised token and optimizer budget; track both-twin correctness separately from ordinary accuracy. No model training or quality result is claimed.

