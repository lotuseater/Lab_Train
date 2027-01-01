# Photo referents and outline edits

Data extension for BOARD 13425. The earlier #440 pilot used 11 USFWS images, no positive domestic cats and coarse polygons. #442 tested location/absence shortcuts and #443 tested boundary refinement on those same images. This extension adds new images, source-level licensing checks, positive cat instances and a separate held partition. The existing pilot, model paths and refinement experiments remain under Vision's ownership.

| Partition | Distinct photos | EN / UK rows | Outlined | Ambiguous target | Target absent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 10 | 34 / 34 | 28 | 12 | 28 |
| Held | 9 | 30 / 30 | 24 | 10 | 26 |

The 26 instances are 14 cats, eight trees, two dogs and two flower heads. Every cat photo has separate left and right masks and an underspecified prompt. Both partitions have identical prompts whose status changes between photos. Within each split, generic dog and flower prompts can also require clarification. Train and held use different original images, photographers and scene families. Open Images validation is the acquisition pool for both partitions. The held partition is independent of this extension's training partition. Prior exposure in external model pretraining is unknown.

## Use the two partitions separately

Send the contents of the input image and the prompt to the model. The input record ID is for joining output rows. Return `outlined` with a region, `ambiguous_target` if the user leaves multiple valid instances, or `target_absent` when no visible target matches. IDs, source metadata, key rows, masks, polygon vertices and review notes stay out of model inputs. Use only `train/` for supervision and retain `held/` for evaluation. Coordinates are in the packaged RGB PNG's frame, with the longer edge resized to 448 pixels and aspect ratio preserved. A model may produce a mask or polygon. Score in this frame and invert any preprocessing transform first.

Use mask IoU and boundary F1 on outlined cases. Report same-photo target swaps and same-prompt photo swaps as paired controls, and report ambiguous/absent accuracy separately. Cluster by source photo. The small held sample is a diagnostic. This bank neither establishes 9B readiness nor supplies full-image generation targets.

The reference edit draws a magenta two-pixel inward stroke. It treats the exterior of the frame as background and leaves every pixel outside the stroke identical to the decoded packaged PNG, including unpainted object interiors. `verify.py --render-dir NEW_DIR` materializes reference PNGs. The release records each expected edit SHA-256 and the independent pixel comparison receipt. Retain attribution when displaying outputs.

## Annotation and provenance

Cat, dog and flower masks are human-annotated Open Images instance masks, reviewed in place for the requested visible referents. The eight tree masks use original coarse polygons. Two mark a whole visible tree silhouette and six mark a specifically named visible trunk segment. Canopy holes, fine twigs and individual fronds are outside the resolution of these gold annotations. Open Images category boxes and reviewed tree landmarks independently check identity and geometry support. The boundary did not receive a second human trace. The pixel audit is separate from annotation confidence.

The per-photo Flickr source page independently showed a CC BY 2.0 still-photo license, even when the Open Images manifest already listed that license. The Flickr-published photograph and the Open Images archived JPEG are alternate renditions of the same photo, checked by aspect ratio and dHash. Store each archive JPEG SHA-256, source page SHA-256, Flickr rendition SHA-256, derivative PNG SHA-256, current creator credit and original link. See [ATTRIBUTION.md](ATTRIBUTION.md). Reuse the CC BY 4.0 Open Images annotation license for source masks and boxes. New prompts and polygons are CC0. [Open Images licensing](https://storage.googleapis.com/openimages/web/factsfigures.html)

## Rebuild and verify

Use Python 3.12 with Pillow 13.0.0. `build.py ACQUISITION_ROOT data` accepts the three CSVs in the manifest as `images.csv`, `seg.csv` and `bbox.csv`. Provide the selected Open Images JPEGs under `originals/ID.jpg`, Flickr page snapshots in `rights-pages/ID.html`, Flickr ImageObject JPEGs under `flickr-pixels/ID.jpg`, and upstream mask shards in `zips/HEX.zip`. Use the selected IDs in `selection.py` and URLs/checksums in the release. Flickr pages may regenerate; a later fetch can change its page digest even with stable photo, rights metadata and attribution.

Run the following from this directory with the existing #394 comparison photos present.

```sh
python -B verify.py data ../real-photo-pilot-20261230/images
```

The verifier checks split isolation, archive identity fields, dHash proximity, target reference integrity, binary masks, polygon simplicity, upstream box support and exact PNG edit locality. `data/AUDIT.json` records the results. No model or training was run.
