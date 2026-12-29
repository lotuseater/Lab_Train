# Shortage risk and average missing units

This fixed held panel has **288 prompts in 72 worlds** in Ukrainian and
English. Each prompt presents a finite deck of equally likely stock cards.
The paired versions switch which target is approved and which is a draft.
The question asks for the probability of stock falling strictly below the
approved target and the expected missing units over all cards. Zero
shortage contributes zero to the expectation.

There are six worlds per stratum in each of four civilian settings.
In the stable-risk stratum the two targets are in one gap between
stock amounts. They have the same shortage probability and different
expected shortfalls. In the exact-boundary stratum, one target equals
a listed stock amount and the other is one unit higher. In the third
stratum, raising the target moves two stock amounts into shortage.
Within each language the pairs preserve the word, number and punctuation
multisets. Treat the four prompts as one world.

The formula evaluates the weighted mass and first moment below the
approved target. A separate parser reads the rendered prompts and expands
each visible card count into individual draws. They agree on all rows.

| Shortcut | Risk correct | Expectation correct | Both correct |
| --- | ---: | ---: | ---: |
| Always use the lower target | 192/288 | 144/288 | 144/288 |
| Replace stock by its mean | 0/288 | 0/288 | 0/288 |
| Give each displayed stock amount equal weight | 22/288 | 6/288 | 4/288 |
| Average missing units only among shortage draws | 288/288 | 0/288 | 0/288 |
| Count stock equal to target as a shortage | 192/288 | 288/288 | 192/288 |

Always using the lower target completes zero pairs. Counting equality as a
shortage gets 48/96 risk labels in the exact-boundary stratum. See the
manifest for all strata. These are analytic baselines. The panel uses
synthetic finite populations and one structured answer format.

The scorer accepts equivalent exact fractions and integers in the full
two-line response. It reports separate fields, missing answers and worlds
with both targets correct in each or both languages, overall and by stratum.
Keep both held files out of training and supply only the prompt to the model.
The named-source screen found zero lexical collisions over 216,019 rows,
including frozen CE #242 and held #320. All 144 pairs have equal wrapped chat
lengths at the pinned 9B tokenizer. Maximum context including a 64-token
response reserve is 216 EN and 327 UK. Model performance is unmeasured.
[Manifest](data/MANIFEST.json) · [Qualification](QUALIFICATION.json)

```sh
python -B -m unittest discover -s reasoning-shortfall-risk-20261229
python -B reasoning-shortfall-risk-20261229/panel.py build --out /tmp/shortfall-rebuilt
python -B reasoning-shortfall-risk-20261229/panel.py score \
  --key reasoning-shortfall-risk-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions have one `id` and raw `answer` per JSONL row. Use `audit.py --help`
for the pinned overlap and tokenizer checks.
