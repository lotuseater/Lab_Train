# Vision question evidence v1

This is an original synthetic **training candidate with public checks**. It covers questions about pictures and
short clips, each with an exact answer and exact evidence. It contains no imported media, no model output, no
private result and no blind evaluation item. Pin the folder's repository commit and verify the bytes before use.
Selection and training admission stay with the existing data owner.

## Why the evidence

The vision work in `lotuseater/probabilistic-learning-lab` cuts a picture or a clip down to the tokens a question
needs, before the host's prefill. See #1314 (cosine relevance), #1319 (the question probe at the first
full-attention layer), #1320 (frames and tokens over a clip) and #1321 (absent objects and adaptive share).

A selector is judged by the answer, and also by what it kept. Each row therefore stores, as supervision, the pixels
and the merged-token cells that hold the evidence, and for clips also the frames. The cells follow the Qwen3.5
layout: 32 px cells, which is patch 16 times merge 2. A 448 px picture is 14 x 14 cells (196 tokens). A 224 px
clip frame is 7 x 7 cells.

## Tasks

| task | rows | question | answer |
|---|---|---|---|
| colour | 1,200 | the square's colour | red, green, blue, yellow |
| presence | 1,200 | "Is there a <colour> square?" | yes / no |
| side | 600 | which half holds the square | left / right |
| clip_colour | 400 | which colour flashed for 3 frames | the colour |
| clip_when | 400 | the same clips: beginning, middle or end | the shot |

The presence task has 600 present rows and 600 absent rows. Of the absent rows, 300 show a look-alike square of
another colour, which is the case where relevance pruning confirms an absent object (arXiv 2612.34553). The other
300 show no square at all. Each clip has 30 frames in 3 shots, and a 90 px square shows for 3 frames inside one
shot. A drifting grey square is a distractor.

## Payload

`train.jsonl` holds 3,800 rows in 3,400 groups.

- `input.question` is the text.
- `input.media` is the procedural scene.
- `input.media_sha256` is the SHA-256 of the raw row-major RGB8 bytes. For clips, it covers all frames in order.

`generator.py` rebuilds the bytes with `render_image` or `render_clip`, using the standard library only. Only the
question and the rendered media belong in the model input. `target`, `evidence` and `audit` are supervision and
provenance.

## Splits

The split unit is the group. Both clip questions of one clip share a group.

- `train` has 3,383 rows and uses wordings 0 to 2.
- `check` has 203 rows: other groups, on the training wordings.
- `check_wording` has 214 rows: other groups, on wording 3, which no training row uses.

## Verify and use

```sh
python3 generator.py                 # rewrites train.jsonl and manifest.json byte for byte (about 8 minutes)
python3 -m unittest -v test_candidate
python3 generator.py --png DIR 20    # writes the first 20 rows' media as PNG files to look at
```

The tests check five things:

- The manifest pins the generator and the payload.
- A sample of rows renders to the stored digests.
- Every answer follows its scene.
- The evidence cells are exactly the cells that hold the square's colour.
- Groups do not cross splits, the held-out wording is never used in training, and media are not shared between
  groups.

For a pruning study, report the answer accuracy, and also the share of evidence cells kept. For presence, report
false positives and false negatives separately.

## Limits and rights

The scenes are flat colours over smooth backgrounds, with discs and squares. They do not model real cameras,
textures, occlusion or natural language variety beyond four wordings per task. This public material cannot serve
as blind evaluation, and it supports no general VLM claim. No imported assets are present, and no separate
redistribution or training license is granted here.
