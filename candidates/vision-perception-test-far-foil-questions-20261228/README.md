# Perception Test far questions with a foil (vision, 28 Dec 2026)

The far bank of vision-perception-test-far-questions-20261228 with far_gone replaced by far_gone_foil (memory agent's
finding, board 8274: far_gone was answered from the last frame alone, by elimination). A far_gone_foil question names
three labels: the object in view at the span's first second S and gone at its last second T, one in view at S and T,
and a foil, a label of the same video in view in none of the span's frames. At T two named labels are absent and at S
two are present, so neither end alone answers it; only S and T together do. far_where as before (its twin asked at T).

- train.jsonl: 1511 rows (far_where 1228 from 104 videos, far_gone_foil 283 from 48), sha256 bbdc4e689a93d58ef1019480a8249009eb42dce94746de7bf767dba049e2f549
- valid.jsonl: 438 rows (far_where 372 from 31 videos, far_gone_foil 66 from 11), sha256 c6ccca81a854429856811498d699d715b42ce8e8bd358f29f68e39bb8ed801e1
- far_gone_foil answer positions balanced (valid 23/22/21). A screen, thin on videos.

## How it was made
The frame-questions package's derivation (boxes_tsv.py, then add_frame_paths.py, under
vision-perception-test-frame-questions-20261225/derivation), with
`build_vision_track_questions --scene --far 8 --per-kind 6 --seed 1228 --far-foil` (lab branch vision-far-foil) in
between, frame paths prefixed by their package. No question or scene object is a person, a body part or anything worn.
Source: Perception Test (CC BY 4.0), the train-20261223 and sample-20261223 packages' boxes.jsonl.
