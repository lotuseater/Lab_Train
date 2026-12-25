# Perception Test frame questions: scene questions at the samples' own frames

Questions about real scenes for the Lab's vision panel r2, learned scene arm (docs/VISION-V1-PANEL.md in
probabilistic-learning-lab): the same kinds as vision-perception-test-scene-questions-20261225 (left_of, count,
moved_most, gone, in_line), built at the 16 sample frames of the Perception Test train sample (240 videos) and
validation sample (60 videos), so that each question's frames exist as pictures. Annotations and frames: **Perception
Test** (Google DeepMind; Pătrăucean et al., NeurIPS 2023 Datasets and Benchmarks, arXiv 2305.13786), **CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/legalcode). Source: https://github.com/google-deepmind/perception_test.

## What is here
- `train.jsonl`: 2654 rows from 240 videos of vision-perception-test-train-20261223.
- `valid.jsonl`: 1882 rows from 59 of the 60 videos of vision-perception-test-sample-20261223 (validation split).
- Each row as in the scene-questions package (`question`, `options`, `answer`, `seconds`, `tracks`, `twin_offset`,
  `scene`), plus `frames`: for each of `seconds`, the frame's path relative to `candidates/` (the sample frame whose
  time rounds to that second).
- `derivation/`: `sample_boxes.py` (boxes at the frames' times from the 1 fps tracks), `boxes_tsv.py` (to the
  builder's TSV), `add_frame_paths.py` (frames per row; rows whose seconds have no frame dropped with their twins).

## How it was made
`build_vision_track_questions --scene --in-line` (seed 1889; train 2 rows a kind and video, validation 6). No question
or scene object is a person, a body part or anything that may be worn (`is_off_limits_label`; garments that only lie
on a table are left out too, since the label cannot tell; 25 Dec 11:10 UTC rebuild).

Counts: train {'left_of': 950, 'count': 676, 'moved_most': 248, 'in_line': 526, 'gone': 254}; validation {'left_of': 696, 'gone': 152, 'in_line': 402, 'count': 510, 'moved_most': 122}.
