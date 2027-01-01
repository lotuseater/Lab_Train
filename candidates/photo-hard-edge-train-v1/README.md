# Bilingual photo training with near-edge backgrounds

BOARD 13914 requested additional supervision after the #526 and #530 photo experiments. This train-only set adds 95 photos from 95 credited creators across 27 annotated classes. It prioritizes buildings (41 photos) and manufactured objects (44), with animals (10) as a control. Building coverage consists of lighthouses and high-rises. The old photo sets, including held #521 and #501, retain their original data.

Each photograph supplies an instance mask and a visually reviewed background point near the edge of that same object. Foreground and background points share a row, and their absolute distances to the object edge differ by at most two pixels on the 448 grid. The verifier rechecks the tolerance after rendering both views. A 15×15 neighborhood around the background point must be clear of all available upstream masks. The verifier also checks the foreground point and the restored 48-grid mask. Background labels refer to the marked scene location. Upstream masks are sparse, so the background location was visually reviewed as well.

Within each view, cues appear in both orders for each requested ordinal. Both members share the question and clean final photo. The reflected counterpart swaps the literal foreground and background coordinates. The verifier checks exact per-world, language and ordinal coordinate balance. A score using only the queried coordinate therefore ties at AUC 0.5 on this set. The set contains 1,520 rows, 760 reciprocal pairs and 95 independent photo clusters. English and Ukrainian each have 380 outline and 380 absence rows. The verified background clearance is 11.05–15.62 pixels (median 12.73). The largest foreground/background clearance difference is 1.873 pixels. The set contains 57 worlds with an off-center foreground cue, 32 masks covering at most 8% of the canvas and 36 worlds with another annotated mask within 36 pixels of the negative anchor. The restored mask IoU averages .917 and bottoms out at .755. No model ran.

## Provenance and split

Photos are Flickr CC BY 2.0 with matching original landing-page license evidence and Open Images metadata. The source manifest records credited creators, original photo IDs and hashes, mask hashes, geometry, reviewed background surfaces, and exact prior registry pins. The verifier screens source and creator IDs, original photo IDs, image SHA-256 and normal/reflected perceptual hashes against the pinned Lab_Train sources, including #513, #521 and #501. Use the full mask for boundary checks and the supplied codec for the outline answer. The transformed views are an engineering control on real photos.

The source photographs and annotations originate in the official **Open Images test partition**. They are assigned to **Lab_Train train only**. Exclude these sources from any downstream Open Images benchmark that treats the original test partition as held. The selected photo IDs are enumerated in `selection.jsonl` and `assets/sources.jsonl`. See [ATTRIBUTION.md](ATTRIBUTION.md) for individual credits and `SOURCE-SCREEN.json` for source metadata hashes and screening counts.

Only `data/train/inputs.jsonl.gz` supplies reader inputs. Join the gold in `key.jsonl.gz` by ID, and use `controls.jsonl.gz` only for explicit ablations. Group by photo/creator when sampling or reporting complete pairs. The entire release is training material, including its internal source folds.

## Rebuild

Use the official Open Images test metadata (`images.csv`, `classes.csv`, `labels.csv`, `seg.csv`), the test mask archives partitioned by first hexadecimal photo ID character, and the original cached archive JPEGs, Flickr pages and Flickr renditions. The shared source helpers use the same cache naming as #521. `acquire_edge.py` and `edge.py scout` reproduce acquisition and candidate geometry screening. Packing uses the frozen, visually reviewed selection.

```sh
dir=candidates/photo-hard-edge-train-v1
tmp=$(mktemp -d)
python -B "$dir/edge.py" pack --repo . --zips UPSTREAM/zips --cache CACHE --assets "$tmp/assets"
python -B "$dir/edge.py" sequence --assets "$tmp/assets" --out "$tmp/data" --frames "$tmp/frames"
diff -qr "$dir/assets" "$tmp/assets"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/edge.py" verify --repo . --zips UPSTREAM/zips --assets "$tmp/assets" \
  --data "$tmp/data" --frames "$tmp/frames" | cmp - "$dir/QUALIFICATION.json"
```
