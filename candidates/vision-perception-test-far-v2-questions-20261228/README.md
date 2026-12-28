# Perception Test far questions v2: foil and balanced where (vision, 28 Dec 2026)

Two shortcuts of the first far bank closed. (1) far_gone was answered from the last frame alone (memory, board 8274):
here far_gone_foil names the gone object, one present at S and T, and a foil never in view in the span. (2) far_where
asked only objects whose quadrant at S differs from the one at T, and the 2B with a 2-frame window learned "never the
quadrant in view" (S rows .55; the 43 of 186 rows whose object still stood in S's quadrant at T-1 only .11): here every
other far_where object stays in one quadrant through the whole span (its twin at T has the same answer), and a moved
object is also out of S's quadrant at T-1. The quadrant in view is right on half the S rows, so only memory tells which.

- train.jsonl: 1350 rows (far_where 1064 from 93 videos, 265 stay / 267 moved at S; far_gone_foil 286 from 48), sha256 f596dd76e0be03ace68274110c5c79868376cadc911ce6f8a4452cdd464eb09a
- valid.jsonl: 392 rows (far_where 326 from 28 videos, 81 stay / 82 moved at S; far_gone_foil 66 from 11), sha256 d4e2e062a339bdf816e24de49d56ac6d75dada4adc883eaa0cbe46a3b8ef5905

## How it was made
The frame-questions package's derivation (boxes_tsv.py, then add_frame_paths.py), with
`build_vision_track_questions --scene --far 8 --per-kind 6 --seed 1228 --far-foil --far-balance` in between, frame
paths prefixed by their package (train-20261223, sample-20261223). No person, body part or anything worn.
Source: Perception Test (CC BY 4.0).
