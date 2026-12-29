# Imagined layouts of order problems, with the statements declared as typed premises (29 December 2026)

The same 1,440 problems, statements, questions, answers and three layouts a row, in the same row order, as
[`imagine-order-rows-20261228`](../imagine-order-rows-20261228/README.md) (read that file first: the row form, the
problems and the limits are described there). One thing differs:

- **The prompt starts with two lines that say the problem in a typed form**, then a line break and the prompt of the
  other pack unchanged:

  ```
  Geometry: A B C D E F G | 1 1 | above F B 0.05; above C A 0.05; left B C 0.05
  Geometry query: left C A
  Letters stand on a page. F is above B. C is above A. B is left of C. Question: is C left of A? Answer with ...
  ```

  The first line names the problem's letters, a page of width 1 and height 1, and one premise for every stated
  relation, in the statements' order (`left A B 0.05`: A stands left of B with a clearance of 0.05 of the page;
  `above` the same from top to bottom). The second line says the relation the question asks about and its pair, in
  the question's order. Neither line holds a fact the prose lacks: no answer, no place of a letter.

The lines are the forms that the Lab's programs read (`labnn/vision_named_prompt.h` and
`labnn/vision_order_witness.h` in probabilistic-learning-lab): a system that writes its own coordinates for the
named letters finds the letters in the first line and can be taught by the premises themselves, so the statements
teach it where letters may stand and no sample layout does. Catalog field `scene_set order-declared`
(`docs/COMBINED-V1.md` section 15a, rule item 12). Made by the Lab's generator; free to copy.

Each row also holds `"header": "geometry"` and `"named_query": {"kind", "a", "b"}`, the asked relation once more,
for a reading apart from the prompt. No program of a run reads `named_query`.

## Files

| File | Rows | Problems | yes | no | unknown | Premises | SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `train.jsonl` | 3,600 | 1,200 | 1,167 | 1,202 | 1,231 | 37,104 | `c9ce772b3d603996b690a4d316415830813346b5d5c15ba3aa007001b962ec31` |
| `valid.jsonl` | 720 | 240 | 236 | 255 | 229 | 8,952 | `ef2296a8cdcbda79f973993a09065fae20572bf5273736358022dfd785a242fd` |

## What was checked

A second reader, written apart from the exporter, read all 4,320 rows:

- Every field of every row but `question`, `header` and `named_query` equals the other pack's row at the same line,
  and the prompt after the two lines equals the other pack's prompt byte for byte. The row keeps its `scene`, so
  one file serves a run that reads given layouts, a run that writes its own, and a run with no memory.
- The first line names exactly the letters of the row's layouts, in their order, and its premises are the prose
  statements one for one, in the same order. A row holds 3 to 26 premises (10.3 on average in training, 12.4 in
  validation) and at most 13 letters, so the longest chain of premises fits the page with the stated clearance.
- The second line and `named_query` say the question's own relation and pair (3,606 ask `left`, 714 `above`).
- Every premise holds, with its clearance, in each of the row's three given layouts (111,312 premise and layout
  pairs in training, 26,856 in validation, none short). The layouts are therefore examples the premises allow; the
  premises were written from the statements and not from the layouts.
- The price is the prompt: 571 characters a validation row on average against 319 (504 against 286 in training).

## Limits

- The first line holds semicolons. A program that reads a row file as a semicolon-separated list (CMake's
  `file(STRINGS)`) must read these files another way.
- The two lines restate the statements and the question in a fixed form. A run on these rows with no memory at all
  is the reference that tells what the fixed form alone gives.
- As in the other pack, a question the statements leave open (`unknown`) is one where layouts exist that answer it
  both ways. The premises allow both; nothing in a row says which layouts a system should write.

## How it was made

`export_imagine_order_rows OUT_DIR --header geometry` (probabilistic-learning-lab
`tools/lab-nn/tests/export_imagine_order_rows.cpp`), the other options at their defaults
(`--train-n 1200 --valid-n 120 --seed 0 --side 336 --margin 0.12`). Run twice it writes the same bytes. The files
are the record; the catalog pins the two digests above.

Assembled by `agent:gluetrain`.
