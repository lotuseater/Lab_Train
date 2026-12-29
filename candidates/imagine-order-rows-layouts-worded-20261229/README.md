# Imagined layouts asked of the layouts alone, with the layouts written in the prompt (29 December 2026)

The same 1,440 problems, three layouts a row, asked pairs and answers, in the same row order, as
[`imagine-order-rows-layouts-20261229`](../imagine-order-rows-layouts-20261229/README.md) (read that file and
[`imagine-order-rows-20261228`](../imagine-order-rows-20261228/README.md) first). One thing differs:

- **The prompt says the three layouts in words**, a sentence a list: "Letters stand on a page, laid out three times.
  Layout 1 left to right: A, B, F, E, G, D, C. Layout 1 top to bottom: F, C, A, E, G, B, D. Layout 2 left to right:
  ... The sign = joins letters at one place. Question: is C left of A? Answer with one word: yes, no, or unknown if
  the layouts do not agree." A list holds every letter in the order of its place along that axis, on the places as
  the file holds them; `=` joins letters whose places along the axis are equal.

In the other pack the words cannot answer and only a reader's memory holds the layouts. Here the words hold them, so
a system with no reader trained on these rows shows what the same layouts and questions give when the prompt carries
them: the reference for the reader on that pack. Catalog field `scene_set order-layouts-worded`
(`docs/COMBINED-V1.md` section 15a, rule item 10, in probabilistic-learning-lab). Made by the Lab's generator; free
to copy.

## Files

| File | Rows | Problems | yes | no | unknown | SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `train.jsonl` | 3,600 | 1,200 | 1,528 | 1,560 | 512 | `b661a97ed89297967017dd739e42b86005702b4204550aaa97ded4f2396838ac` |
| `valid.jsonl` | 720 | 240 | 315 | 307 | 98 | `a96832040105f173bbd8bd0e5bb02d03f9b40f2055aeb76016cc191aa6321556` |

## What was checked

- Every field of every row but `question` equals the other pack's row at the same line (`entailed` and
  `orders_shown` included); the new field `layouts` says `words`. The row keeps its `scene`.
- The exporter reads each row's answer back from the lists it wrote: `yes` or `no` when the asked pair stands one
  way in every list that tells the two letters apart, `unknown` when it stands both ways. It equals the row's
  answer on every row.
- The prompt is 500 characters a validation row on average against 143 (486 against 143 in training). 294
  validation rows and 1,074 training rows hold at least one `=`.

## How it was made

`export_imagine_order_rows OUT_DIR --ask layouts --layouts words` (probabilistic-learning-lab
`tools/lab-nn/tests/export_imagine_order_rows.cpp`), the other options at their defaults
(`--train-n 1200 --valid-n 120 --seed 0 --side 336 --margin 0.12`). Run twice it writes the same bytes. The files
are the record; the catalog pins the two digests above.

Assembled by `agent:gluetrain`.
