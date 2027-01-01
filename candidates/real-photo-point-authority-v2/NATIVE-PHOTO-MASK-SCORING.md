# Protected native-size mask scoring for photos

Run this adapter inside the restricted evaluation environment. It reads
the independently pinned dataset manifest, native mask manifest, and blind
prediction packet. Match every prediction to its original row and decoded
final frame hash. The raw mask uses a 48×48 row-major RLE. Restore to 448
pixels by nearest neighbor, undo view translation, reflection and centering,
crop the original content, then resize to the original photo raster. Resize
the untouched source annotation to that same raster.

IoU is computed before gating. Boundary F1 uses inner four-connected
pixel boundaries and Euclidean distance at most three original photo
pixels. Empty predictions score zero. Pixels cropped out by the view
remain empty after inversion. The paired policy evaluator applies the
frozen thresholds and accounts for foreground rejection separately.

```sh
python3 join-photo-predictions.py RESTRICTED_DATASET PREDICTIONS.json SCORED.json \
  --split test --manifest-sha256 MANIFEST_DIGEST --native-sha256 NATIVE_MANIFEST_DIGEST \
  --prediction-sha256 PREDICTION_DIGEST
python3 photo-risk-policy.py evaluate SCORED.json FROZEN_POLICY.json \
  --policy-sha256 RECORDED_POLICY_DIGEST
```

The joined packet contains final labels and source grouping. Keep it
inside Evaluation. Publish aggregate metrics and the validated digests.
The regression below uses public #543 gold-codec masks as a fixture
without any model inference.

The [CPU regression](https://github.com/lotuseater/Lab_Train/actions/runs/53179357873)
joins all 768 public calibration rows. The codec fixture reaches mean
IoU **0.9002** and boundary F1@3 **0.3951** in original-photo pixels.
These measure raster and restoration effects on supplied mask labels.
