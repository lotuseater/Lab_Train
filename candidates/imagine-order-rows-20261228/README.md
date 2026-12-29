# Imagined layouts of order problems, as scene rows (28 December 2026)

Rows for the Lab's joined trainer (stage C catalog field `scene_set order`; `docs/COMBINED-V1.md` section 15a in
probabilistic-learning-lab). Everything here is made by the Lab's own generator from random draws: no text, picture
or annotation of anyone else is in it, and it may be copied freely.

## What a row is

An order problem told in words, with a question about two of its letters, and the problem's *imagined scene*: three
layouts of the letters on a page, each of which fits every stated relation.

- The problems are `labnn/reasoning/spatial_order.h` pair problems: letters on a line or a grid, statements
  "A is left of B." and "A is above B.", a question "is A left of B?" (or "above"). The answer is `yes`, `no` or
  `unknown`, from the transitive closure of what is stated, never from a hidden layout. The first question of a
  problem asks the two ends of a chain (yes or no) or an end against the other chain's end (unknown), so it needs
  the whole chain.
- The layouts are the formaliser's placement from the stated relations alone: twelve starts from random places, each
  moved until every relation holds, scaled into the page; the three kept are the first whose letters would not cover
  one another when drawn at 336 pixels, then the others. This is the construction of
  `tools/lab-nn/tests/experiment_vision_imagine_look.cpp` (vision's imagine-and-look), so a row here and a problem
  there are made the same way.
- The row form is that of the scene questions (`labnn/vision_scene_rows.h`), so the same stream and reader read it:
  `video` (the problem's id), `kind`, `question` (the statements and the question), `options`
  (`["yes", "no", "unknown"]`), `answer` (index into options), `reply` (`"words"`: the row answers in the option's
  word, not in a letter), and `scene`: three lists, one a layout, each the letters with `label`, centre `x`, `y`
  in [0, 1] and a nominal size `w`, `h`. Also `class` (`decided` or `unknown`), `shape`, `depth`, `distance` (the
  shortest chain of statements that decides the question, 0 if none), `chain` (the depth for a problem's first
  question, 0 for the others) and `question_index`.
- `kind` is `order-SHAPE-LAYOUT-eNN-CLASS`: path or diamond, line or grid, the number of letters, the class. Another
  row of the same kind from another problem therefore has the same letters, and its layouts are the matched control.

## Files

| File | Rows | Problems | Decided | Unknown | SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| `train.jsonl` | 3,600 | 1,200 | 2,369 | 1,231 | `3302be3f9e8da9694538319e40c2af5e3694a9a19756dbc3c7637dc1d3270ecf` |
| `valid.jsonl` | 720 | 240 | 491 | 229 | `0364dec1eb0a6cc121f0dfce23fbd2e4ec54a66cf7940efe7a50362d366ac30a` |

`train.jsonl`: path orders of depth 1 to 4. `valid.jsonl`: 120 path orders of other draws (`order-dev-…`), then 120
diamond orders of depth 2 to 4 (`order-unseen-…`), a shape `train.jsonl` never holds.

## What to know before reading a result on it

- In every decided row each of the three layouts shows the answer (491 of 491 in `valid.jsonl`).
- In an unknown row the three layouts may all agree on the asked pair: they do in 128 of the 229 unknown rows of
  `valid.jsonl` and disagree in 101. A reader that only compares two places is wrong there: "unknown" has to come
  from the statements. This is by design (three layouts cannot show every freedom), and a result on these rows is
  read by class.
- The layouts are made from the generator's own relations, not from a system's reading of the text: they are the
  exact (gold) construction, the bound for a system that would lay the problem out itself.

## A second pack with other layouts

[`imagine-order-rows-spread-20261228`](../imagine-order-rows-spread-20261228/README.md) holds the same rows with the
three layouts picked to show the most of what the statements leave open (the unknown questions shown as open rise
from 101 to 142 of the 229 in `valid.jsonl`).

## How it was made

`export_imagine_order_rows OUT_DIR` (probabilistic-learning-lab `tools/lab-nn/tests/export_imagine_order_rows.cpp`)
with its defaults: `--train-n 1200 --valid-n 120 --seed 0 --side 336 --margin 0.12`. The program refuses to write a
file in which a layout breaks a stated relation; two runs on the same machine gave the same bytes. The files, not
the program, are the record: the catalog pins the two digests above.

Assembled by `agent:gluetrain`.
