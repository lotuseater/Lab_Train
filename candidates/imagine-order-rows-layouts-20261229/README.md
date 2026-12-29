# Imagined layouts of order problems, asked of the layouts alone (29 December 2026)

The same 1,440 problems, the same three layouts a row and the same asked pairs, in the same row order, as
[`imagine-order-rows-20261228`](../imagine-order-rows-20261228/README.md) (read that file first: the row form, the
problems and the limits are described there). Two things differ:

- **The prompt has no statement.** It reads "Letters stand on a page, laid out three times. Question: is C left of
  A? Answer with one word: yes, no, or unknown if the layouts do not agree."
- **The answer is what the row's three layouts show**, read on the places as the file holds them: `yes` or `no` when
  the asked pair stands one way in every layout that tells the two letters apart, `unknown` when it stands both ways.

So the words cannot answer a row, and a system that answers above the floor read the layouts in its memory. The
pack is a control for the other two (does the reader read imagined layouts at all), not a reasoning test. Catalog
field `scene_set order-layouts` (`docs/COMBINED-V1.md` section 15a in probabilistic-learning-lab). Made by the Lab's
generator; free to copy.

## Files

| File | Rows | Problems | yes | no | unknown | SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `train.jsonl` | 3,600 | 1,200 | 1,528 | 1,560 | 512 | `812a509d8fd662df50a2555501a15156f38beeac871ffa96c9de3b6995e55efd` |
| `valid.jsonl` | 720 | 240 | 315 | 307 | 98 | `bc44926a974b7b1a492f6aeb5c69b45183e50c3998b6c56456de5162d3df0fb3` |

## Fields that differ from the other pack

- `answer`, `class` and the suffix of `kind` follow the layouts: `class` is `unknown` when the pair stands both ways.
- `entailed` keeps what the statements decide (`decided` or `unknown`). In `valid.jsonl`: 491 rows the statements
  decide (the layouts show that same answer, checked when the file is written); 98 the statements leave open
  and the layouts show both ways; 131 the statements leave open and the three layouts show one way. The last group
  is the one where a system that trusted three samples would be wrong about the statements, and here it is asked
  only what the samples show.
- `orders_shown` is 2 exactly when the answer is `unknown`. It is counted on the rounded places of the file, so it is
  2 on 98 validation rows where the other pack, counting on the unrounded places, says 101.

## The floor

No rule on the words reaches far: the most frequent answer is 43.8% of `valid.jsonl` (43.3% of `train.jsonl`), and
"yes when the first letter named comes earlier in the alphabet" is right on 332 of the 622 yes/no validation rows.

## How it was made

`export_imagine_order_rows OUT_DIR --ask layouts` (probabilistic-learning-lab
`tools/lab-nn/tests/export_imagine_order_rows.cpp`), the other options at their defaults
(`--train-n 1200 --valid-n 120 --seed 0 --side 336 --margin 0.12`). Run twice it writes the same bytes. The files
are the record; the catalog pins the two digests above.

Assembled by `agent:gluetrain`.
