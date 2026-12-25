# Perception Test frame questions: scene questions at the samples' own frames

Questions about real scenes for the Lab's vision panel r2, learned scene arm (docs/VISION-V1-PANEL.md in
probabilistic-learning-lab): the same kinds as vision-perception-test-scene-questions-20261225 (left_of, count,
moved_most, gone, in_line), built at the 16 sample frames of the Perception Test train sample (240 videos) and
validation sample (60 videos), so that each question's frames exist as pictures. Annotations and frames: **Perception
Test** (Google DeepMind; Pătrăucean et al., NeurIPS 2023 Datasets and Benchmarks, arXiv 2305.13786), **CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/legalcode). Source: https://github.com/google-deepmind/perception_test.

## What is here
- `train.jsonl`: 2980 rows from 240 videos of vision-perception-test-train-20261223.
- `valid.jsonl`: 2073 rows from 60 videos of vision-perception-test-sample-20261223 (validation split).
- Each row as in the scene-questions package (`question`, `options`, `answer`, `seconds`, `tracks`, `twin_offset`,
  `scene`), plus `frames`: for each of `seconds`, the frame's path relative to `candidates/` (the sample frame whose
  time rounds to that second).
- `derivation/`: `sample_boxes.py` (boxes at the frames' times from the 1 fps tracks), `boxes_tsv.py` (to the
  builder's TSV), `add_frame_paths.py` (frames per row; rows whose seconds have no frame dropped with their twins).

## How it was made
`build_vision_track_questions --scene --in-line` (seed 1889; train 2 rows a kind and video, validation 6). No question
or scene object is a person, a body part or worn clothing.

Counts: train {'left_of': 954, 'count': 710, 'moved_most': 312, 'in_line': 690, 'gone': 314}; validation {'left_of': 708, 'gone': 181, 'in_line': 526, 'count': 528, 'moved_most': 130}.
