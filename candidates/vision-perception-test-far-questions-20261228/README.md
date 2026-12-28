# Perception Test far questions: visual memory beyond the window

Questions about the first frame of an 8-frame span, asked at its last frame, for the Lab's visual memory studies
(docs/VISION-V1-PANEL.md and VISION-GLUE-ANALYSIS.md in probabilistic-learning-lab; owner 28 Dec, board 7999): a host
that sees only the last frames of the span needs a memory to answer. Annotations and frames: **Perception Test** (Google
DeepMind; Pătrăucean et al., NeurIPS 2023 Datasets and Benchmarks, arXiv 2305.13786), **CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/legalcode). Source: https://github.com/google-deepmind/perception_test.

## What is here
- `train.jsonl`: 1892 rows from the 16 sample frames of the 240 videos of vision-perception-test-train-20261223
  (far_where 1234, far_gone 658).
- `valid.jsonl`: 528 rows from the validation sample vision-perception-test-sample-20261223 (far_where 372 from 31
  videos, far_gone 156 from 26 videos).
- Kinds (labnn/vision_track_questions.h build_far):
  - far_gone: "Which of the A, the B and the C was in view at second S and is no longer in view at second T?", S the
    span's first frame, T its last; exactly one of three objects unique at S is absent at T. No twin.
  - far_where: "At second S, where was the A: top left, top right, bottom left or bottom right?", A unique at S and T
    and in another quadrant at T (both 0.05 or more from the middle lines). Twin: the same object asked at T.
- Each row: `question`, `options`, `answer`, `seconds` (the 8 seconds of the span), `tracks` (the asked
  objects' track ids), `twin_offset`, `scene` (per second: label, centre, size), `frames` (paths relative to
  `candidates/`).

## How it was made
The frame-questions package's derivation (boxes_tsv.py, then add_frame_paths.py, under
vision-perception-test-frame-questions-20261225/derivation), with
`build_vision_track_questions --scene --far 8 --per-kind 6 --seed 1228` in between, and the frame paths prefixed by
their package. No question or scene object is a person, a body part or anything that may be worn
(`is_off_limits_label`). Rows whose seconds have no sample frame were dropped with their twins (37 train, 6 valid).
