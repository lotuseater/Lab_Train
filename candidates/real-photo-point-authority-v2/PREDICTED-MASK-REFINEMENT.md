# Adaptive edge refinement on actual Qwen predictions

Replay the fixed #536 predictions on #521 with the existing C++23
#529 refiner at `6bece377fa0d5c2f9b1e35e29ae6c4e4ef3bf05a`.
The predictions include both training seeds with the same fixed gate.
Require the matching decoded 448×448 clean image, query marker
anchor, 48-grid mask and source ID. Run adaptive refinement on an
existing mask only. Any raw mask that misses the anchor stays
unchanged. The refiner preserves covered anchors, and its declared
pixel-change budget and fallback are checked.

| Foreground metric | Before | After |
| --- | ---: | ---: |
| F1 at 3 pixels, all queries | 0.07134 | 0.07598 |
| F1 at 3 pixels, accepted queries | 0.09521 | 0.10141 |
| IoU, all queries | 0.30866 | 0.30871 |
| Both-correct pairs, seed average | 34/520 | 34/520 |
| Background selections, each seed | 196/520 | 196/520 |

Average before/after changes by source, then resample the 65 sources
together with all rows and both seeds. The F1 difference is +0.00464
with a percentile interval [0.00305, 0.00639]. The IoU difference is
+0.000051 with interval [-0.000148, 0.000205]. Changes applied on
900/1172 outlined outputs, including background false selections.
Only the transformed 448-pixel views are scored here. The #530
48-grid mask score uses a different raster, so its count of correct
masks differs slightly. The lack of a gate improvement follows from
preserving both absence and existing selection decisions.

Rebuild #521 frames with its committed sequence generator and compile the
pinned C++23 refiner. Run `python3 evaluate-predicted-refinement.py
PREDICTIONS.jsonl FRAMES_DIR REFINER`. The input predictions have the
#536 file SHA-256 fixed in the script. The [CPU run](https://github.com/lotuseater/Lab_Train/actions/runs/53193258420)
reports exact per-seed counts. These are Qwen mask-head predictions
on the exposed diagnostic panel. Combined 9B and #501 held remain
unopened. Keep this refiner opt-in pending independent evidence.
