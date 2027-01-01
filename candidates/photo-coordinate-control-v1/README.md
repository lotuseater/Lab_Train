# Held photo coordinate control

Independent source extension requested in BOARD 13852 after [#517](https://github.com/lotuseater/Lab_Train/pull/517). This bilingual held-only diagnostic tests visual selection independently of marker center. It contains 65 new photograph sources and creators: 41 animals, 20 manufactured objects and four buildings. The four architecture worlds are a small coverage slice. The original #501 held set remains separate.

Every photo supplies one human-annotated object mask and one reviewed background point near its boundary. The background point is screened against **all** upstream masks in the photo. The selected foreground and background anchors have the same vertical coordinate. Two translated and horizontally reflected views swap the literal 448-grid coordinates of the two anchors. Translation moves the reflection axis away from canvas center in 61 of 65 worlds. In those worlds, the foreground sits nearer the center column in one view and the background sits nearer it in the other. A transform rejects crops that remove more than 5% of the mask, and a separate decoder checks the restored 48-grid mask.

Each view has a reciprocal pair per language and requested ordinal. Both members have the same final photo, question and frame count. Opposite cue order changes the correct answer from outline to absence. Withheld inputs remove the markers and sham inputs recolor only the unused marker. The alternate reflected view keeps the same cue coordinates while reversing their meaning. Across 130 views there are 1,040 rows, evenly split by language and by presence, in 520 reciprocal pairs. Count observations in 65 source clusters. Reflections, languages, ordinals and reciprocal members share their creator/source fold.

## Coordinate baseline

`BASELINE.json` uses the five-fold x/y-only control of #517 with the same 24-unit gate, seeds 17/29, mini-batch size and optimizer schedule. It reports both the published pooled-magenta position proxy and the literal centroid of changed cue pixels. The proxy may move slightly with the underlying image colors. The literal position has exactly identical positive and negative distributions in every source, language, ordinal and held fold. Any deterministic function of that location alone must tie at AUC 0.5. The median background clearance is 15 pixels on the 448-grid (range 11.18–15.52). Mean/minimum mask codec IoU is .919/.725. The published proxy averages .93155 AUC on #513 and .49993 on this held panel. At the fixed logit threshold the fitted gate rejects every held cue, including all 520 positives. The literal center gives .50000 AUC for each seed. This is a synthetic-geometry diagnostic on licensed photos, with separate raw-photo coverage needed for general accuracy claims. No encoder or host model is loaded.

## Rebuild

The source indices and ZIP layout match #513. Cache the selected archive JPEGs, verified Flickr pages and licensed Flickr renditions in that release's cache format. See [ATTRIBUTION.md](ATTRIBUTION.md) for source credits and `SOURCE-SCREEN.json` for selection counts. The prior provenance manifests, including the pinned #513 train sources and #501 held worlds, are part of the overlap audit. Run from the repository root.

```sh
dir=candidates/photo-coordinate-control-v1
tmp=$(mktemp -d)
python -B "$dir/assemble.py" pack --repo . --zips UPSTREAM/zips --cache CACHE --assets "$tmp/assets"
python -B "$dir/assemble.py" sequence --assets "$tmp/assets" --out "$tmp/data" --frames "$tmp/frames"
diff -qr "$dir/assets" "$tmp/assets"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/verify.py" --repo . --zips UPSTREAM/zips --assets "$tmp/assets" \
  --data "$tmp/data" --frames "$tmp/frames" | cmp - "$dir/QUALIFICATION.json"
python -B "$dir/coordinate_baseline.py" --data "$tmp/data" --frames "$tmp/frames" \
  --reference-data candidates/photo-history-diverse-v1/data --reference-frames REFERENCE_FRAMES
```

Only `data/held/inputs.jsonl.gz` is runner input. Use the separate key after output. Never send world, fold, variant or answer metadata to a visual reader. Coordinate calibration folds are confined to this diagnostic and do not change any training bank.
