# Held JPEG region-growth comparison

Matched CPU comparison of coarse box only, color region growth from its centre, and identical growth from a KLT-style structure-tensor seed. It uses the checked-in held JPEG bytes and the approximate reference polygons. Four positive targets on three photos (bird, cabin, left and right trunks), three shifts apiece, one language to avoid counting the same pixels twice. The held landscape and absent-target/missing-image rows are excluded from boundary refinement. These twelve shifts are repeated measurements, not independent photos.

The coarse proposal is an 8-pixel inflated reference bounding box snapped to a 16-pixel grid, with shifts (0,0), (−12,+10) and (+12,−10) before snapping. This controls for semantic localization while testing refinement. It is not a 9B prediction. Growth reuses the idea in [vision_instruct_edit.h](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/tools/lab-nn/include/labnn/vision_instruct_edit.h): four-neighbor flood, fixed seed RGB, channel tolerance 24. This standalone implementation confines growth to the coarse box. It falls back to the box for a fill below 5% or above 90% of that box, or above 25% of the frame. The KLT-style anchor chooses the largest centre-weighted smaller eigenvalue of the local grayscale gradient tensor, searching a 4-pixel grid over the central half of the same box. It borrows the structure-tensor idea from [vision_point_track.h](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/tools/lab-nn/include/labnn/vision_point_track.h) and uses no temporal tracking.

| Arm | Mean mask IoU | Mean target recall | Mean off-target pixels | IoU≥.5 | Box fallbacks | Seed inside gold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Box only | .465 | 1.000 | 25,723 | 3/12 | — | — |
| Centre + grow | .449 | .754 | 20,500 | 4/12 | 7/12 | 11/12 |
| KLT-style + grow | .465 | 1.000 | 25,723 | 3/12 | 12/12 | 7/12 |

Centre growth improves the left trunk (one additional IoU≥.5), but drops large parts of the right trunk. Its lower off-target count comes with lost foreground coverage. Both seeds fail the fill-size checks on the bird and cabin. Every tensor-seeded fill is below the 5% floor, so its final result is entirely fallback. Keep this corner-seed variant off by default. For the upcoming model arm, establish the actual object location first, then compare against a refinement that uses multiple foreground/background seeds or a local boundary prior on the same model proposals. Report selection, spill, target recall and paired same-photo results separately.

The algorithm ran in V8 with the pinned Apache-licensed [jpeg-js decoder](https://github.com/jpeg-js/jpeg-js/tree/9ccd35fb5f55a6c4f1902ac5b0f270f675750c27), using strict decoding. Input JPEG Git blobs were previously verified against the source pilot; Node reproduction additionally rechecks SHA-256 before decoding. No weight model was loaded.

To replay on Node 18+, provision `jpeg-js@0.4.4` on Node's module path (e.g. `npm install --no-save --ignore-scripts jpeg-js@0.4.4` in a disposable checkout). From this directory run `node verify-region-growth.mjs`. The script checks all per-target, per-shift result records.
