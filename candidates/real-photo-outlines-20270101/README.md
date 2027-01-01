# Real-photo outline pilot

The pilot uses 11 already-in-repo U.S. Fish and Wildlife Service Public Domain photographs from the [real-photo pilot](../real-photo-pilot-20261230/README.md), pinned upstream at `736550e581927244323f94308733e085114846dc`. It adds manually traced coarse visible-region polygons in the delivered 448×448 coordinate frame. No new photo bytes are redistributed. The existing photo manifest records source pages, credit, rights, image digests and preprocessing. New annotations and prompts are CC0. Independent human review is pending. This is a development pilot for interface and control testing.

| Source split | Photos | English / Ukrainian rows | Positive rows | Target absent |
| --- | ---: | ---: | ---: | ---: |
| Train | 7 | 25 / 25 | 12 | 38 |
| Held | 4 | 17 / 17 | 8 | 26 |

An additional eight held-derived image-absent controls are isolated in `controls.jsonl`. They reuse the exact positive prompts with the image removed and expect `need_image`. The normal held rows include identical-prompt image swaps, e.g. the bird versus the pond, and same-image target changes, e.g. left versus right trunk. The photo IDs inherit the source and credit disjoint split from the upstream pack. A domestic cat is an absence control here; there are no positive cats. The tree pilot includes a train pine and held trunk regions. The polygons approximate coarse visible shapes, including some occlusion and fine-boundary uncertainty.

## Train, score and display

For multimodal supervised training use only the decoded photo and `prompt` as input. Serialize `answer` as compact JSON and supervise those output tokens. Keep image path, source IDs, class fields, rights, and annotated points outside the model input. Feed the real vision tower with its normal spatial preprocessing; keep the crop/letterbox transform and invert it before scoring if predictions are made in a different frame. Keep both languages from one photo together. Do not merge held or missing-image controls into training. The requested operation has one polygon and an abstention when the image or the target is missing. `outline.mjs` validates bounds, area, duplicate vertices and self-intersection, rasterizes points at pixel centres for IoU and renders an outline over the unchanged original JPEG as a separate SVG layer.

Node 18+ commands from this directory:

```sh
node tool.mjs verify
node tool.mjs render photo-07-tree_trunk_left-en sample.svg
node tool.mjs score predictions.jsonl
```

`render` uses the gold outline for inspection. Pass a fourth argument with a predicted answer JSON file to render model output. Predictions for `score` are JSONL objects of the form `{"id":"heat-free-row-id","answer":{"status":"outlined","points":[[12,12],[24,12],[18,24]]}}` with actual IDs from the held/control files. Score all rows, including omissions. Report positive IoU and IoU≥.5 separately from absent-target and absent-image accuracy. Also compare both-correct for left/right and paired photo swaps, and use a constant location/shape baseline. Use source-clustered metrics after expansion. Overlay preserves the exact source JPEG bytes and changes only the stroke layer.

## 9B+ integration and expansion

The Stage C picture stream presently scores fixed answer options. It does not accept this pack as-is. Reuse its real-pixel and causal-control paths, add an isolated free structured-answer stream/generation eval, validate the generated action before editing, and use the existing client image path to show the composition. Measure missing-image behavior and segmentation accuracy separately from rendering. A small development set alone is insufficient for 9B training. Acquire independently validated instance masks for ordinary categories including cats and trees, starting with the [Open Images V7 segmentation resources](https://storage.googleapis.com/openimages/web/download_v7.html). Screen and record the exact per-image reuse license, attribution, original/derived checksums and upstream instance ID, and split by source and near-duplicate cluster. Preserve genuine hard negatives and same-photo different-instance prompts, and keep an independent held acquisition. No bulk mirror or training run is included.

### Semantic selection before boundary refinement

Run `node tool.mjs baseline` for a train-only location prior. It uses the target label and median box coordinates from English training positives, checks only whether an image is present, and never reads pixel content. On the current held set the prior passes 0/8 outlines at IoU≥.5 (mean IoU .188), 12/26 visible-image absence cases, and 8/8 missing-image controls. Both-correct is 0/16 for same-prompt different photos and 0/2 for same-photo different targets, while a gold-as-prediction sanity check is 16/16 and 2/2. Counts include both languages and are not independent statistical samples.

For a model/no-training comparison, obtain top candidate cells from question-conditioned visual features and keep mask generation and text understanding separate. The existing [local region edit primitives](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/tools/lab-nn/include/labnn/vision_instruct_edit.h) can grow/rank a region from a coarse per-image seed. Use that as a proposal or refinement baseline alongside the raw model polygon. Retain the original polygon/abstention if the region leaks, is too large, or disagrees with the intended region. A Shi–Tomasi structure-tensor score from the [point tracker](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/tools/lab-nn/include/labnn/vision_point_track.h) can optionally rank candidate seed reliability in textured interiors; it does not establish object identity or provide an outline. Compare refinement OFF, region-grow ON, and grow plus corner-cue. Match candidate inputs and measure both-correct, IoU, background spill and latency on fixed held photos. Free-run held generation stays outside the training set.
