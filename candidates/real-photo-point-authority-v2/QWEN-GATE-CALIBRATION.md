# Freeze the Qwen gate on the #543 calibration panel

Use the 48 independent #543 calibration photos and the manifest
`229bcb06bdcf4a883403e36014d526648e87dc542ae4158c451133061266193d`.
The exporter fixes seed 17 before inference. The mask is the #530
annotated-only head. The baseline is the original five-member #537
gate and the candidate is mixed95, both using their seed-17 recipe.
Fit neither arm on calibration. Run the frozen heads and gate scores on
calibration, then select one cutoff with
[the coverage-matching rule](PHOTO-RISK-POLICY.md). No final rows or
labels are used. The creator identity hash uses the creator profile
with whitespace and trailing slash removed and case folded. Hash the
literal registered photo and duplicate-family IDs. Final evaluation
must use the same canonicalization and provenance bindings.

Rebuild the #543 calibration frames as described in
[its README](../photo-gate-risk-calibration-v1/README.md). Rebuild the
#534 training frames in sequence mode from its committed assets.
Check that their data tables match the commits, then run

```sh
python3 calibrate-qwen-gate.py /tmp/cal-frames /tmp/edge-frames /tmp/calibration.json
python3 photo-risk-policy.py calibrate /tmp/calibration.json /tmp/qwen-policy.json --curve /tmp/calibration-curve.json
```

Give Evaluation the frozen policy and independently recorded policy
digest. Keep the unseen test key and joined inputs out of this workflow.
#521 remains diagnostic and #501 held remains unopened.

## Frozen result

At seed 17 the prior and candidate each accept **260 of 384**
calibration foregrounds. The candidate cutoff is
`-0.2872506082057953`, applied as a strict greater-than
comparison. The policy file SHA-256 is `efc2cfe0481b30fbc9930413a72f5746ba28a0e28217941dabe604e5b1be0bf5`.
The [artifact](https://github.com/lotuseater/Lab_Train/actions/runs/53172121126/artifacts/18415253319)
contains the policy and sweep. Its expiration is 2027-04-01.
[The receipt](qwen-calibration-receipt.json) records every public pin.
This is a coverage-matched calibration result. Final scoring awaits
the independent authorized Evaluation route.
