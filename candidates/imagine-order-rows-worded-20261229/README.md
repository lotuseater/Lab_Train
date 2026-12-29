# Imagined layouts of order problems, with the layouts also written in the prompt (29 December 2026)

The same 1,440 problems, statements, questions, answers and three layouts a row, in the same row order, as
[`imagine-order-rows-20261228`](../imagine-order-rows-20261228/README.md) (read that file first: the row form, the
problems and the limits are described there). One thing differs:

- **The prompt also says the three layouts in words**, between the statements and the question, a sentence a list:
  "Three layouts that fit the statements. Layout 1 left to right: A, B, F, E, G, D, C. Layout 1 top to bottom: F, C,
  A, E, G, B, D. Layout 2 left to right: ... The sign = joins letters at one place." A list holds every letter of the
  problem in the order of its place along that axis, on the places as the file holds them; `=` joins letters whose
  places along the axis are equal.

The two lists of a layout hold everything it tells about the order of any pair, so a system with no reader that is
trained on these rows gets the same imagined layouts as one whose reader holds the row's `scene`, carried by words.
The pack is the reference for the reader's arms: does the memory carry a layout as well as the prompt does. Catalog
field `scene_set order-worded` (`docs/COMBINED-V1.md` section 15a, rule item 10, in probabilistic-learning-lab).
Made by the Lab's generator; free to copy.

## Files

| File | Rows | Problems | yes | no | unknown | SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `train.jsonl` | 3,600 | 1,200 | 1,167 | 1,202 | 1,231 | `9c16fac87e50c6b816d2f08c7d434b428bf4c661b260bca042ea5935a234a002` |
| `valid.jsonl` | 720 | 240 | 236 | 255 | 229 | `23abf9393b2f738865f4c3e53f2ef51af17c7f1b476b628796101b366eac9128` |

## What was checked

- Every field of every row but `question` equals the other pack's row at the same line; the new field `layouts` says
  `words`. The row keeps its `scene`, so one file serves a run with a reader and a run without.
- The exporter reads each row's asked pair back from the lists it wrote and holds the result against the places:
  a pair the statements decide stands that way in all three written layouts, and a pair they leave open stands both
  ways in the lists exactly when it does on the places as the file holds them (rounded). In `valid.jsonl` that is
  98 rows; `orders_shown`, counted before rounding, says 101, and in the 3 other rows the lists show one order and
  one tie. A second reader, written apart from the exporter, read all 720 validation answers back the same way.
- The price is the prompt: 715 characters a validation row on average against 319 (668 against 286 in training).
  294 validation rows and 1,074 training rows hold at least one `=`.

## A limit

As in the other pack, three layouts are samples: on the 128 validation rows the statements leave open and the three
layouts show one way, the written lists agree with each other and the answer is still `unknown`.

## How it was made

`export_imagine_order_rows OUT_DIR --layouts words` (probabilistic-learning-lab
`tools/lab-nn/tests/export_imagine_order_rows.cpp`), the other options at their defaults
(`--train-n 1200 --valid-n 120 --seed 0 --side 336 --margin 0.12`). Run twice it writes the same bytes. The files
are the record; the catalog pins the two digests above.

Assembled by `agent:gluetrain`.
