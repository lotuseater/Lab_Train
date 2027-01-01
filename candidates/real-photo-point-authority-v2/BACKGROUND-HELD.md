# Fixed photo gate transfer to a position-matched panel

The benchmark uses 65 photo sources and 520 reciprocal foreground/background
pairs from [#521](../photo-coordinate-control-v1/README.md). Two views of
each photo swap the coordinates of foreground and background. Captions
specify the first or second marker. The probe routes that ordinal by
string and reconstructs all marker frames with the original fixture
builder. A digest checks each decoded input. The test checks cue parity
for withheld and sham controls. The published literal coordinate AUC is
0.5. No #501 held images or scoring keys are used.

The original mask decoder and original gate use the exact #519 training
recipe on 25 #492 training photos. For the refit gates, reconstruct each
of the five #519 gate members with that member's training rows from #513
and the original normalization. Take the arithmetic mean of the five
logits before thresholding at zero. Each held frame is processed without
using its foreground/background labels or mask. Load the held scoring
key after predictions, inside the evaluator. No threshold tuning or fit
uses any #521 labels. Seeds are 17 and 29. Only 28×28 frozen features and
the same predicted binary mask are compared within each encoder.

Both counts the pairs whose foreground mask meets the overlap criterion
and whose background mask is empty. Correct foreground masks need at
least 0.5 IoU. Foreground IoU includes zeros for rejected positives and
averages per source. AUC uses gate logits before intersecting with the
mask. Each count averages the two seeds.

| Tower | Gate | Foreground accepted /520 | Foreground correct /520 | False /520 | Both /520 | Foreground IoU | AUC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen | raw | 516 | 38 | 520 | 0 | 0.2334 | 0.5 |
| Qwen | original | 476 | 36 | 438 | 2 | 0.221 | 0.6286 |
| Qwen | refit | 386 | 36 | 196 | 12 | 0.1957 | 0.7734 |
| Qwen | refit_local | 396 | 36 | 192 | 8 | 0.1984 | 0.7758 |
| DINOv2 | raw | 512 | 70 | 520 | 0 | 0.2852 | 0.5 |
| DINOv2 | original | 474 | 68 | 400 | 16 | 0.2668 | 0.717 |
| DINOv2 | refit | 396 | 70 | 52 | 66 | 0.2448 | 0.9077 |
| DINOv2 | refit_local | 412 | 70 | 56 | 64 | 0.2515 | 0.9142 |

The paired comparison resamples the 65 source photos with replacement. Average seeds within each source, then compare the two rates on that source's eight pairs. Bootstrap 10,000 samples using the same generator and percentiles as [the grid report](PATCH-GRID.md). Bounds describe this held panel.

| Contrast | Event | Change in percentage points | Lower | Upper |
| --- | --- | ---: | ---: | ---: |
| Qwen refit vs original | Both correct | 1.92 | -0.38 | 4.62 |
| Qwen refit vs original | False selection | -46.54 | -57.31 | -35.77 |
| Qwen refit vs original | Correct foreground mask | 0 | -1.15 | 1.15 |
| Qwen refit vs original | Foreground accepted | -17.31 | -27.69 | -7.69 |
| DINOv2 refit vs original | Both correct | 9.62 | 4.62 | 15.77 |
| DINOv2 refit vs original | False selection | -66.92 | -76.92 | -56.54 |
| DINOv2 refit vs original | Correct foreground mask | 0.38 | 0 | 1.15 |
| DINOv2 refit vs original | Foreground accepted | -15 | -23.85 | -6.54 |
| DINOv2 vs Qwen refit | Both correct | 10.38 | 5.38 | 16.15 |
| DINOv2 vs Qwen refit | False selection | -27.69 | -36.54 | -19.23 |
| DINOv2 vs Qwen refit | Correct foreground mask | 6.54 | 2.69 | 11.15 |
| DINOv2 vs Qwen refit | Foreground accepted | 1.92 | -2.69 | 6.54 |

Run the existing #521 fixture rebuild in sequence mode with `--frames`
and check the output data against the checked-in packet. Then run

```sh
python3 photo-history.py /tmp/photo-memory --gap 0
python3 background-held.py /tmp/photo-memory /tmp/coord-frames qwen-grid
python3 background-held.py /tmp/photo-memory /tmp/coord-frames dino-grid
```

The [CPU run](https://github.com/lotuseater/Lab_Train/actions/runs/53154433061)
and [per-source results](background-held-results.json) include both seeds.
This measures static mask and gate performance with an externally routed
ordinal. Combined generation, memory retention and GPU cost require
separate tests. Keep #521 held for this fixed diagnostic.

## Interpretation and CPU cost

Refitting improves background rejection for both encoders on the coordinate
control. DINOv2 improves the both-correct rate. For Qwen the paired interval
for that rate includes zero. Correct foreground masks remain rare and the
additional local features yield no clear benefit for both-correct pairs.
Keep the Qwen tower and evaluate DINOv2 as a teacher for the mask branch.

The feature loops processed 302 views in 1185.49 seconds for Qwen and
82.81 seconds for DINOv2-small, on separate CPU runners. These timings
include generating the other grids in the shared extractor and exclude
decoder fitting, weight loading and model serving.
