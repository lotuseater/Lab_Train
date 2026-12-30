# Outdoor scenes with text and image answers

Original 224×224 illustrations of foxes, rabbits, birds, oak and pine trees, houses, hills and ponds. English and Ukrainian. The subject is an ordinary illustrated scene. There are no third-party assets. Data and generator: CC0 1.0 Universal.

| Task | Answer type | Train | Held |
| --- | --- | ---: | ---: |
| Identify the object on the left | Text | 96 | 48 |
| Draw the requested scene | SVG image | 96 | 48 |
| Swap the main objects and preserve the background | SVG image | 96 | 48 |

There are 24/12 train/held scene families, with 48/24 distinct PNGs and the same number of matching SVG references. Held changes background, palette and object placement ranges. Each reading pair uses identical question text and swaps which object is left. Four object combinations are shared across splits, so this is a style/layout transfer check. It does not test entirely novel object combinations.

Each image-answer row has a real SVG target and corresponding PNG preview. The user-facing answer should render the image. For drawing, accept any rendering that satisfies object identity, position and background requirements. For editing, check the object swap and background preservation. The canonical files are reproducible references. Pixel equality is a reproducibility check and is unsuitable as the sole score for generated illustrations.

```sh
node generate.cjs /tmp/outdoor-scenes-v1.zip
cmp outdoor-scenes-v1.zip /tmp/outdoor-scenes-v1.zip
node verify.cjs outdoor-scenes-v1.zip
```

Pass only the question and optional input PNG to the model; keep family IDs, reference SVG/PNG and expected bindings on the training-target or scorer side. Preserve whole families and their translations across splits. For reading report both-correct on swapped pictures, with a separate image-off control. The verifier decodes the indexed PNGs and tests pair identity, coverage, safety of the SVG reference structure, nontrivial pixel change and fixed raster margins. Its minimum changed-pixel count is 5,582. No Combined model or renderer comparison has run.

See PHOTO-INTAKE.md for a separate real-photograph acquisition request. The illustrated scenes do not count as real-photo coverage.
