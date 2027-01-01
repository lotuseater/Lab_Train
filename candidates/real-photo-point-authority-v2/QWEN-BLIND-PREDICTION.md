# Prompts-only final Qwen runner

This runner shares the seed-17 mask and gate reconstruction used in
[the frozen #546 calibration](QWEN-GATE-CALIBRATION.md). Run it in the
authorized input-only environment with a separately obtained digest for
the exact gzip packet. Rows have exactly `id`, `question` and three
`frames` entries. Each frame filename is its decoded RGB SHA-256 plus
`.png`. The runner verifies the packet digest, decoded frame bytes,
row IDs and marker ordinal.

```sh
python3 predict-qwen-gate.py INPUTS.jsonl.gz FRAMES TRAIN_EDGE_FRAMES PREDICTIONS.json \
  --input-sha256 INPUT_DIGEST
```

`TRAIN_EDGE_FRAMES` is a regeneration of the existing #534 training
fixtures. The runner reconstruction sees only existing training labels.
The fresh packet contains no key, cluster mapping, expected answers or
native-size gold masks. Output contains `input_sha256`, existing
`provenance` pins, and rows with `id`, `frame_sha256`, `grid_size`
48, an ungated row-major mask in `runs`, `raw_nonempty`, and the
two logits. Empty masks have `runs: []`. Runs alternate background
and foreground with a zero allowed at the start. Send these predictions
and their SHA-256 to Evaluation through the agreed restricted route.
Only Evaluation joins metric rows and the key for
[the frozen policy scorer](PHOTO-RISK-POLICY.md). The caller supplies
the verified #546 policy digest. The final test packet stays restricted.

The regression moves the public #543 scoring tables outside the runner
inputs, predicts, then rejoins calibration labels in a separate process.
The coverage and provenance checks use the already-frozen #546 policy. #521 is diagnostic and
#501 held remains unopened.

## CPU verification

[The successful CPU run](https://github.com/lotuseater/Lab_Train/actions/runs/53183279216)
confirmed identical prompt order, decoded RGB and marker tensors in both
readers. The provenance matches #546. The blind runner emitted 768 rows,
and the independent calibration replay accepted 260 foregrounds with each
of the two thresholds fixed in #546. The rejoined numerical packet differs
at the byte level across workflows. Coverage equality does not establish
identical logits or per-row decisions. Retain the actual prediction hash
for each run. Final model scoring still requires the authorized isolated
test route.
