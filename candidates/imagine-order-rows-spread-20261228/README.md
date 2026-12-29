# Imagined layouts of order problems, worlds picked for spread (28 December 2026)

The same 1,440 problems, questions, answers and row order as
[`imagine-order-rows-20261228`](../imagine-order-rows-20261228/README.md) (read that file first: the row form, the
problems and the limits are described there). Only each row's `scene` differs: which three of the twelve layouts
that fit the statements the row holds. Catalog field `scene_set order-spread`
(`docs/COMBINED-V1.md` section 15a in probabilistic-learning-lab). Made by the Lab's generator; free to copy.

## The choice

The other pack keeps the first three layouts whose letters would not cover one another when drawn. This pack keeps
the three that show the most of what the statements leave open: over the axes on which the problem states a
relation, the three layouts in which the largest number of letter pairs stand in both orders (ties: the earliest
three in the other pack's order). The choice reads the twelve layouts only, never a question or an answer, so a
system that lays a problem out itself can make it. A pair the statements order stands the same way in all twelve
layouts, so every decided row still shows its answer in each of its three (491 of 491 in `valid.jsonl`).

## Files

| File | Rows | Problems | Decided | Unknown | SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| `train.jsonl` | 3,600 | 1,200 | 2,369 | 1,231 | `9c2cedb69ad593a43afe8fc350c8f76eb0d525c54a3187ee7daebfe75434463c` |
| `valid.jsonl` | 720 | 240 | 491 | 229 | `98d44546ef8c3c6cd417bbdddd426e82de0299498a409ab761ba484bdb8244e3` |

## What the choice changes

Unknown questions whose two letters stand in both orders in the row's three layouts, as the exporter counts them
on the unrounded places:

| File | first three | spread | both orders anywhere among the twelve | unknown questions |
| --- | ---: | ---: | ---: | ---: |
| `train.jsonl` | 514 | 841 | 909 | 1,231 |
| `valid.jsonl` | 101 | 142 | 158 | 229 |

(The files round places to four decimals; counted on the files the spread numbers are 840 and 141, the first-three
numbers 515 and 101.) So this pack shows about 62% of the validation's unknown questions as open against 44%, and
71 of the 229 are not shown open by any of the twelve layouts: under either choice "unknown" cannot be read from the
layouts alone.

Each row carries the counts itself (`orders_shown`, `orders_among_twelve`; see the other pack's README). Against the
other pack, of the 229 unknown validation questions 93 are shown in both packs, 49 only here, 8 only there, 79 in
neither.

## How it was made

`export_imagine_order_rows OUT_DIR --worlds spread` (probabilistic-learning-lab
`tools/lab-nn/tests/export_imagine_order_rows.cpp`), the other options at their defaults
(`--train-n 1200 --valid-n 120 --seed 0 --side 336 --margin 0.12`). The files are the record; the catalog pins the two
digests above.

Assembled by `agent:gluetrain`.
