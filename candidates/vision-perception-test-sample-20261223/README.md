# Perception Test sample: 60 real videos as frames, questions and "when" rows

Real videos for the Lab's vision studies, taken from the **Perception Test** validation split (Google DeepMind;
Pătrăucean et al., NeurIPS 2023 Datasets and Benchmarks, arXiv 2305.13786). Videos and annotations are licensed
**CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/legalcode). This package changes them as described below.

**Attribution:** Perception Test: A Diagnostic Benchmark for Multimodal Video Models, Pătrăucean, Smaira, Gupta, et
al., 2023. Source: https://github.com/google-deepmind/perception_test.

## What is here
- `frames/VIDEO_NN.jpg`: 16 frames per video, at the centres of 16 equal parts of the video, or of the part before
  the benchmark's cut frame where one is given. They are scaled to a long side of 336 px and saved as JPEG.
  `frames.sha256` lists every frame's digest.
- `videos.json`: per video, its skill area in the selection, its frames, the source frame ids, the frame rate and the
  frame count.
- `rows.jsonl`: 358 rows.
  - `mc_question` (242): the benchmark's three-option questions, with options, `answer_id`, area, reasoning and tags.
    `freq_answer_id` holds the option most often right for the same question text across the rest of the
    validation split, with this sample's videos left out. It is the benchmark's warning baseline, 0.583 here,
    against 1/3 chance.
  - `action_when` (116): "When does this happen in the video: ACTION? Answer beginning, middle or end." It is made
    only from actions that occur once and last at most a third of the video; the answer is the third that holds
    the action's middle. `evidence_frames` lists the sample frames inside the action.
- `manifest.json`: sources with sha256, the exact members read from the 70 GB video archive, the selection rule,
  counts and payload digests.
- `derivation/`: the data-prep scripts that made it: `zip_range.py` reads single members of the remote archive by
  HTTP range requests, `derive.py` picks the videos and writes frames and rows, and `freq_baseline.py` adds the
  baseline. They are local prep tools, not Lab code.

## Selection
15 videos per skill area (memory, abstraction, physics, semantics), chosen among validation videos with action
segments, in the order of `sha256("lab-train-20261223:" + video id)`. A video is counted once. The questions per
area follow from those videos: physics 82, semantics 80, abstraction 55, memory 25.

## Use
- Split by video: keep every row of a video together. The study (`experiment_vision_real.cpp` in the Lab
  repository) holds out its first `calib_n` videos for its label-free calibration.
- Report the `freq` baseline beside every score. The paper's warning is that models fell below it.
- The videos show consenting participants filmed for the benchmark. Use them to evaluate vision only, never to
  identify anyone.
- Training is not admitted here (`training_allowed` false in the registry). This is the validation split, so keep
  it for evaluation.

The full set (11,609 videos with object tracks, point tracks, action and sound segments, and questions) is registered
as the external source `perception-test-v1`, without copying.

## boxes.jsonl (added 25 Dec 2026)
One row per sample frame: `video`, `frame` (0-15), `path`, `t` (seconds) and `objects`, the annotated objects at that time
(`track`, `label`, box centre `x`, `y`, size `w`, `h` in [0, 1]), interpolated linearly between a track's two annotated
timestamps around the frame's time when both lie within 1.1 s of it and neither is masked (`derivation/sample_boxes.py`,
from the validation split's object-tracking annotations, CC BY 4.0). No person, body part or worn clothing.
960 frames, 13,529 boxes (garments and worn accessories left out on 25 Dec 11:10 UTC, as a person, a body part or what may be worn never is).
