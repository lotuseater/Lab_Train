# Visual contact identity sets v1

This is an original synthetic **training candidate** for preserving ambiguity
when two same-colour objects merge into one visible component. It contains no
imported media, model output, private result or blind evaluation item. Pin the
folder's repository commit and verify every byte before use. Selection and
training admission remain with the existing data owner.

## Payload and task

`train.jsonl` contains 480 unique 18 × 32 × 32 binary pixel sequences. Decode
`input.pixels` with strict base64 then zlib into row-major uint8 values. The
actor called A is the left object in the first frame. Predict the sorted set of
identity transitions consistent with the visible sequence: `bounce`, `pass`,
or both. Only `input` belongs in the model input; `target` is supervision and
`audit` is provenance. In particular, never feed cue family, contact duration,
phase, placement or latent variant to a pixel model.

The grid uses contact lengths 1, 3, 5 and 7, five horizontal phases and eight
vertical placements. In 160 symmetric rows, pass and bounce have byte-identical
pixels, so the two latent counterfactuals are collapsed into one row whose
acceptable set contains both labels. In 320 size-cued rows, the initially left
actor has a smaller visible radius, so the two continuations differ in pixels
and receive singleton sets. There are no duplicate pixel sequences and no
identical input with contradictory top-1 targets.

The corresponding independent diagnostic and scientific limits are in
`lotuseater/probabilistic-learning-lab` PR #786, ordinary merge
`830b188635bc16378bb1dfccea4ee89e57058940`. This candidate does not turn that
practical adoption decision into a registered verdict.

## Verify and use

Run with Python 3.12 and no third-party dependencies:

```sh
python3 generator.py
python3 -m unittest -v
```

For a classifier, use a set-valued loss or explicit set serialization; do not
arbitrarily choose one symmetric latent label. Keep all rows sharing `group`
together in any split. Phase and placement are transformations of the same
small renderer family, not independent scene programs. Any evaluation must use
untouched renderer families and should report set coverage, mean set size,
abstention coverage and selective accuracy as well as forced top-1 accuracy.

## Limits and rights

The renderer contains only deterministic disks, binary pixels and exact
connected components. It supplies actor identity by construction and does not
model textured appearance, partial visibility, real cameras or real video.
This public material cannot serve as blind evaluation data and supports no VLM
or general tracking claim. External overlap has not been cleared. No imported
assets are present; no separate redistribution license is granted here.

## Offline metric audit

Run `python3 evaluate_sets.py predictions.jsonl` from this directory.
Each prediction is an object with an opaque matching `id` and a nonempty
`labels` array, e.g. `["bounce","pass"]`. The ID is join metadata, not
model input (it encodes the latent variant). Only the input field may reach
the model. The evaluator runs after prediction and never invokes a model.
Coverage means gold set is a subset of the prediction; exact means equality.
False singleton uses ambiguous rows as denominator; correct singleton uses
identifiable rows; joint group requires all three exact matches. Counts,
denominators and rates are returned. Run `python3 -m unittest test_evaluate_sets -v`.
These are training-data metric controls, not blind evaluation or model results.
