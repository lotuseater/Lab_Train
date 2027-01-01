# Export open-picture predictions for independent scoring

The Native #6430 result records normal and no-image outputs. This CLI
accepts the pinned result JSON or its enclosing Native receipt. It
validates the #6430 open manifest, mask format, row and frame parity,
and rounding from normalized source anchor to source and square pixels.

```sh
python3 extract-native-picture.py RESULT.json PREDICTIONS.json \
  --result-sha256 RESULT_DIGEST --manifest-sha256 OPEN_PACK_DIGEST
```

Only EOS-complete answers enter `answer`. The exporter keeps an explicit
absence, explicit ambiguity, malformed reply, and truncated reply distinct.
The raw RLE is in the declared 24, 48 or 64 grid. The hash refers to the
source PNG file bytes. The evaluator can use that hash and the source pixel
point to apply the same optional refiner to the normal and no-image arms.
It joins labels separately and computes IoU, boundary F1 and anchor
preservation. Use the exact same raw outputs for both refinement conditions.

The CLI exports no answer keys or teacher-forced NLL. The current Native
#6430 runner itself reads public benchmark targets for its in-process metrics.
The exporter cannot convert that runner to a sealed inference path.
The [CPU regression](https://github.com/lotuseater/Lab_Train/actions/runs/53191281632)
uses synthetic receipt rows. A Combined 9B prediction receipt is pending.
