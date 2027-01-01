# Photo gate calibration and independent scoring

Compare the original Qwen gate replayed in #537 at its fixed zero logit
threshold against the mixed95 gate from #537. Freeze the #530 supervised
mask head and the input and mask preprocessing. A gate accepts an
existing nonempty raw mask only when its logit exceeds its threshold.

On calibration, sweep every distinct eligible candidate score and report
source-linked coverage and background errors. Select the threshold
closest to the number of accepted foregrounds under the original policy.
When that difference ties, prefer the threshold that does not undershoot
coverage. If thresholds give the same coverage, use the highest candidate
foreground breakpoint. Background outcomes are excluded from selection.
Tied logits cannot split across opposite decisions. Record the policy
SHA-256, calibration manifest digest and calibration accepted counts
before opening any final scoring packet.

```sh
python3 photo-risk-policy.py calibrate calibration.json policy.json --curve curve.json
python3 photo-risk-policy.py evaluate test.json policy.json --policy-sha256 RECORDED_DIGEST
```

Keep the final labels and joined test packet with Evaluation. Run the CLI
locally in that environment. Publish aggregate results and digests, and
keep raw labels and the joined packet private. The calibrated policy can
also stay with Evaluation. The scorer checks that its digest is fixed and
that no hashed source, creator or duplicate family overlaps. These
identities must use the same canonical normalization across splits.
Data's upstream provenance and perceptual deduplication remain necessary.
#521 stays diagnostic. #501 stays sealed.

## Packet contract

A JSON object has `split` (`calibration` or `test`),
`manifest_sha256`, `provenance` with SHA-256 pins for `mask`,
`baseline`, `candidate` and `preprocess`, and a `rows` list. Each
row has `id`, `pair`, hashed `source`, `creator`, `duplicate`,
`family` (animals, buildings or made objects), boolean `present`,
boolean `raw_nonempty`, and finite `baseline_logit` and
`candidate_logit`. A pair has exactly one foreground and one background
row from the same source. Both arms reuse an identical raw mask. All test
foreground rows also carry `iou` and `boundary_f1` for that raw mask
against native-size gold. The independent scorer supplies those quantities.
Use F1 at three source pixels with the same declared mask restoration
in calibration and test. Calibration does not require the mask metrics.

Foreground coverage is the share of foregrounds with an accepted
nonempty mask. A correct mask needs IoU ≥ 0.5. Both-correct also requires
empty output on the reciprocal background row. Rejected foregrounds
contribute zero to all-foreground IoU and F1. Accepted-only metrics use
only accepted foregrounds and are null when the denominator is zero.
Report each family separately. Paired intervals for changes in coverage,
false-selection rate, and both-correct resample the complete source
clusters 10,000 times. Test synthesis, native-size metric extraction,
and Combined inference are distinct from this policy code.

The [synthetic CPU CLI test](https://github.com/lotuseater/Lab_Train/actions/runs/53170924181)
exercises tied thresholds, feasible counts, immutable output, policy digest
validation, split checks, input pin drift and malformed reciprocal pairs.
It contains no actual evaluation labels.
