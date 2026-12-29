# First match under a stopping rule

This fixed held panel has **432 prompts in 108 worlds**. A short Ukrainian
or English scenario describes a uniform draw without replacement from items
with two markers. Drawing stops at the first match to the selected marker or
at a fixed draw limit. The answer gives the unconditional probability of a
first match at a specified draw, then the probability of that same event
conditional on seeing a match by the limit.

Each world has two marker selections in each language. Swapping the
selections preserves the counts and the word, number and punctuation
multisets. All pairs change the conditional probability. At draw 2,
both arms have the same unconditional probability because the prefix
contains one item of each type. That is a stable control for the first
answer field. At draws 1 and 3, both fields change. There are three worlds
for every combination of four civilian settings, three limits (3, 4, 5)
and three requested draws (1, 2, 3). Treat the four prompts in each world
as one evaluation unit.

The builder compares an exact falling-factorial calculation with an
independent enumeration of the marker sequences consistent with the
visible prompt. Enumeration weights each prefix by the number of
ordered draws of distinct items it represents. It can enumerate draws
past an early stop because each prefix is a continuation of the
same uniform permutation, and only the first matching position affects
the event. Both methods agree on every row.

| Baseline | Unconditional | Conditional | Full answer |
| --- | ---: | ---: | ---: |
| Always use marker M | 288/432 | 216/432 | 216/432 |
| Return the unconditional probability twice | 432/432 | 0/432 | 0/432 |
| Draw with replacement | 144/432 | 0/432 | 0/432 |

Always using M completes zero matched pairs. All baselines are broken down
by language, limit, target draw and setting in the manifest. These are
analytic baselines. The panel uses one response format and four settings.
It carries no model accuracy or transfer estimate.

Send only the held prompt to the model and keep the key and prompts out of
training. The scorer accepts equivalent fractions in a complete two-line
response and tracks missing, field-level and full-answer correctness.
It reports worlds completed in both languages, neither language, or only
one. A model completes a language within a world by answering both marker
variants in full.

The qualification uses the frozen CE #242 lexical screen and named prior
banks, including #316, #317 and both parts of #319. It found zero lexical
collisions across 215,587 rows. All 216 pairs have equal chat lengths at
the pinned 9B tokenizer with thinking disabled. Maximum contexts,
including a 64-token generation reserve, are 189 EN and 294 UK.
[Manifest](data/MANIFEST.json) · [Qualification](QUALIFICATION.json)

```sh
python -B -m unittest discover -s reasoning-stopping-rules-20261229
python -B reasoning-stopping-rules-20261229/panel.py build --out /tmp/stopping-rules-rebuilt
python -B reasoning-stopping-rules-20261229/panel.py score \
  --key reasoning-stopping-rules-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions contain one `id` and one complete raw `answer` per JSONL row.
`audit.py --help` lists the inputs for the pinned overlap and context checks.
