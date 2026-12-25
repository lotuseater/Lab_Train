# Perception Test scene questions: questions about real scenes from object tracks, with each row's scene

Questions for the Lab's vision panel r2 (docs/VISION-V1-PANEL.md in probabilistic-learning-lab), built from the
object-tracking annotations of the **Perception Test** (Google DeepMind; Pătrăucean et al., NeurIPS 2023 Datasets and
Benchmarks, arXiv 2305.13786). The annotations are licensed **CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/legalcode). This package changes them as described below.

**Attribution:** Perception Test: A Diagnostic Benchmark for Multimodal Video Models, Pătrăucean, Smaira, Gupta, et
al., 2023. Source: https://github.com/google-deepmind/perception_test.

## What is here
- `train.jsonl`: 18,851 rows from 2,181 of the 2,184 videos of the train split.
- `valid.jsonl`: 8,547 rows from every 6th video (in name order) of the validation split (983 videos).
- `train_in_line.jsonl` (5,430 rows) and `valid_in_line.jsonl` (2,570 rows, the same validation videos): the
  higher-order kind `in_line` ("At second S, are the A, the B and the C roughly in a line?"), built with `--in-line`
  from the same videos. Each question's twin is another triple of the same video with exactly the same pairwise
  summary (x and y ranks, every gap at least .05) and the other answer, so any rule built on pairwise relations scores
  .50 on the pairs. The `--in-line` build leaves every row of `train.jsonl` and `valid.jsonl` byte-identical.
- `derivation/derive_tracks.py`: annotations to one row per box (local prep, not Lab code).

Each row: `video`, `kind`, `question`, `options`, `answer` (index into options), `seconds` (the seconds it looks at),
`tracks` (the track ids it is about), `twin_offset` (the row of its twin, relative, 0 if none) and `scene`: for each of
`seconds`, the annotated objects of that second (`label`, box centre `x`, `y` and size `w`, `h` in [0, 1]).

Kinds (labnn/vision_track_questions.h): `left_of` (yes/no; its twin swaps the two objects and the answer flips),
`count` (1-4; its twin asks another label of the same frame whose count differs), `moved_most` (three objects; its
twin asks which moved least), `gone` (which of three objects of a second is not in view a second later). An object is
named by its label only where the label is unique in the frames the question looks at.

## People
No question asks about a person, a person's body part or anything that may be worn (`is_off_limits_label`: first word
person, people or human, or last word a body part or person word, such as person-dress, right-hand, leg; or a garment,
shoe or worn accessory, such as tshirt, pants, shorts, shoe, a whole-label cap, hat or watch). Perception Test labels a
person's t-shirt or shorts as objects beside garments that are only handled, and the label cannot tell them apart, so
every garment is left out (25 Dec 11:10 UTC rebuild; the first build kept them). Such objects are
also left out of `scene`. There are no track ids in `scene` and nothing about anyone's appearance.

## How it was made
1. `derive_tracks.py all_train.json all.tsv` and `derive_tracks.py all_valid.json valid.tsv` (all videos).
2. `build_vision_track_questions --tsv all.tsv --out train.jsonl --scene` and
   `build_vision_track_questions --tsv valid.tsv --out valid.jsonl --scene --every 6` (seed 1889, 2 rows a kind and
   video at most). Frames are merged by the rounded second (one track's timestamp can differ from the rest of its
   second by tens of ms), each track once.

## Blind baselines (the most frequent answer of a kind in train, scored on valid)
left_of .50, count .49, moved_most .34, gone .34 by option position; in_line .50.
