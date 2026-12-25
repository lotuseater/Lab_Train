# Perception Test train sample: 240 real videos as frames, questions and "when" rows

Real videos for training the Lab's first trained visual part (the vision reader, docs/VISION.md V1 in the Lab
repository), taken from the **Perception Test** train split (Google DeepMind; Pătrăucean et al., NeurIPS 2023 Datasets
and Benchmarks, arXiv 2305.13786). Videos and annotations are licensed **CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/legalcode). This package changes them as described below.

**Attribution:** Perception Test: A Diagnostic Benchmark for Multimodal Video Models, Pătrăucean, Smaira, Gupta, et
al., 2023. Source: https://github.com/google-deepmind/perception_test.

## What is here
- `frames/VIDEO_NN.jpg`: 16 frames per video, at the centres of 16 equal parts of the video, or of the part before
  the benchmark's cut frame where one is given, scaled to a long side of 336 px, JPEG. `frames.sha256` lists them.
- `videos.json`: per video, its skill area in the selection, its frames, the source frame ids, the frame rate and the
  frame count.
- `rows.jsonl`: 1,360 rows: `mc_question` (1,012; three options, `answer_id`, area, reasoning, tags) and
  `action_when` (348; made as in the validation sample).
- `manifest.json`: sources with sha256, the exact members read from the 28 GB train video archive, the selection rule,
  counts and payload digests.
- `derivation/`: the data-prep scripts (`derive.py ... 60 train`, `zip_range.py`); local prep tools, not Lab code.

## Selection
60 videos per skill area (memory, abstraction, physics, semantics) among train videos with action segments, in the
order of `sha256("lab-train-20261223:" + video id)`. Questions per area: physics 301, abstraction 297, semantics 286,
memory 128.

## Use
- Train here, test on `candidates/vision-perception-test-sample-20261223` (validation split): the two share no video.
- The videos show consenting participants filmed for the benchmark. Use them for vision only, never to identify
  anyone.

## boxes.jsonl (added 25 Dec 2026)
One row per sample frame: `video`, `frame` (0-15), `path`, `t` (seconds, frame_ids / frame rate) and `objects`, the
annotated objects at that time (`track`, `label`, box centre `x`, `y` and size `w`, `h` in [0, 1]). Boxes are
interpolated linearly between a track's two annotated timestamps around the frame's time, when both lie within 1.1 s of
it and neither is masked (`derivation/sample_boxes.py`, from the train split's object-tracking annotations, CC BY 4.0).
No person, body part or worn clothing is included. 3,840 frames, 45,632 boxes (garments and worn accessories left out on 25 Dec 11:10 UTC, as a person, a body part or what may be worn never is). For the crop-descriptor identity study
(experiment_vision_crop_identity in probabilistic-learning-lab).
