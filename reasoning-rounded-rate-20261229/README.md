# Recovering integer counts from rounded percentages

This held panel has 320 Ukrainian and English prompts in 80 worlds.
A report gives a total and a published whole percentage. Each pair
changes the selected reporting rule between truncation and rounding
to the nearest integer with ties rounded up. The labels swap while
the rule definitions, numbers, word and punctuation multisets stay
fixed. Each answer gives the attainable minimum and maximum count
and the number of possible counts, including explicit impossibility.

Sixteen worlds belong to each stratum, balanced across four civilian
settings. `stable` has the same nonempty answer under both rules.
`changed` has two distinct nonempty answers. `floor_only` and
`nearest_only` each have exactly one feasible rule. In `exact_half`,
both rules have a solution and a half-percent boundary distinguishes
rounding up from ties-to-even. Total sizes and report ranges differ
between strata because their arithmetic feasibility differs.

The builder converts a half-open percentage interval to integer bounds.
An independent parser reads the selected rule and enumerates all counts,
using quotient and remainder to implement rounding. Both methods agree
on every rendered prompt.

| Shortcut | Complete rows |
| --- | ---: |
| Always truncate | 192/320 |
| Always round to nearest with ties up | 192/320 |
| Use ties-to-even for nearest | 288/320 |
| Multiply reported rate by total and round to a single count | 132/320 |

A constant reporting rule completes only the 32 stable language pairs,
with 0/128 in the changing strata. Ties-to-even gets 32/64 complete rows
in the exact-half stratum and fails every pair in that stratum.
These are analytic baselines.

Send only the prompt and keep both files outside training. Join the full
raw response with the held key. The scorer checks the two-line response
and reports bounds, counts, missing rows and complete paired worlds by
stratum and language. Both arms per language must pass to complete the
world in that language. Treat the 80 worlds as independent units.
The named-source screen includes frozen CE #242 and the recent
probability, ordinary-language and code panels. It finds zero collisions
across 216,755 rows. See the pinned context census for chat length parity.
This panel uses synthetic finite counts and one exact response format.
No model run. [Manifest](data/MANIFEST.json) · [Qualification](QUALIFICATION.json)

```sh
folder=reasoning-rounded-rate-20261229
python -B -m unittest discover -s "$folder"
python -B "$folder/panel.py" build --out /tmp/rounded-rate-rebuilt
python -B "$folder/panel.py" score --key "$folder/data/held-key.jsonl.gz" \
  --predictions predictions.jsonl
```

Predictions contain `id` and `answer` strings. See `audit.py --help` for
the pinned lexical and context check inputs.
