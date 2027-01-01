# Expanded point-authoritative photo bank

A separate expansion for BOARD 13513 and [Lab_Train #465](https://github.com/lotuseater/Lab_Train/pull/465). It adds 47 source-verified real photos, with no reused creator, original ID, exact photo or near-image match to #450/#452 or the earlier USFWS pilot. Creators were assigned to a split before selection. #465, #450/#452 and named or advisory-point controls stay frozen. This expansion is data only.

| Split | New scenes | Full masks | Nearby pairs | Reviewed background points | EN / UK rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 33 | 66 | 20 | 15 | 81 / 81 |
| Held | 14 | 28 | 9 | 7 | 35 / 35 |

Seven categories are represented in each split: cats, dogs, birds, flowers, tableware, fruit and farm animals. Each photo contributes two distinct foreground masks. In every bilingual photo group, model input uses the same image and generic instruction. Only the structured point changes, with no target names, attributes, or pixel coordinates in the text. Background points were visually reviewed and tested against a 17×17 neighborhood containing no pixels of either supplied instance. A nearby pair has some mask pixels within 12 source-frame pixels in Chebyshev distance. Treat translated rows and point variants of one scene as correlated. Keep the held partition out of any supervised or validation-driven tuning data.

Each photo has an individually verified Flickr CC BY 2.0 still-photo record, paired with the Open Images archive rendition. The rights-page and image bytes, original mask annotations and full released PNG masks have separate hashes. All source masks are from human Open Images annotations and were checked in the packaged image frame. The checks include a visual screen for degenerate or irrelevant referents. Boundary regions remain the original annotations after nearest-neighbor projection. See [Attribution](ATTRIBUTION.md) for original photos and credits. [Open Images license](https://storage.googleapis.com/openimages/web/factsfigures.html)

## Codec and runner contract

The candidate uses a fixed **48×48** full-image row-major run-length mask, starting with a background run. All positive training answers pass both the full-mask anchor test and restored-mask anchor test, with neither anchor touching the alternate instance's restored mask. The builder screens at restored IoU ≥.72. The held evaluator should retain the full-resolution parent PNG as gold. Measure compact-to-full codec fidelity separately from model predictions and compare raw masks with any later refinement.

| Split and grid | Mean IoU | Min IoU | Anchor hits |
| --- | ---: | ---: | ---: |
| Train 24×24 | .800 | .584 | 65/66 |
| Train 32×32 | .833 | .566 | 65/66 |
| Train 48×48 | .881 | .751 | 66/66 |
| Held 24×24 | .851 | .577 | 28/28 |
| Held 32×32 | .881 | .707 | 28/28 |
| Held 48×48 | .913 | .795 | 28/28 |

The original #465 pilot was independently rechecked at 24, 32, 48 and 64. Its train target `40a6a19e94fa6b0d-0` lost the original anchor at 24×24 (IoU .406). The same exact point is restored at 48×48 (IoU .709, below the extension floor). At 64×64 it reaches IoU .757. Keep this target flagged for a separately qualified 64×64 pilot, full-mask scoring, or exclusion from compact supervision. No #465 labels, masks or anchors were rewritten.

The measured compact JSON positive target averages about 147 tokens at 48×48 versus 68–71 at 24×24 on the deployed 2B/9B tokenizer. The longest 48×48 answers are 471 train and 292 held tokens before model wrappers or other tokens. Match actual full-answer CE exposure, enforce no truncation and explicitly qualify the larger grid in Native before training. The catalog, decoder and model remain Vision's responsibility.

For model input, use the decoded image relative to the data directory, generic prompt and the integer 0–1000 anchor, then map the anchor through the actual image transform. Keep filenames, counterpart identities, gold runs and masks out of the model context. Report per-photo both-correct on the two positive points, wrong-instance selection, background abstention and protected-pixel edits separately. The reference edit is a local inward stroke. The verifier checks the exact decoded source pixels outside that stroke after a lossless PNG round trip.

## Rebuild and audit

Use Python 3.12, Pillow 13.0.0 and NumPy. Download the three Open Images CSVs using the [#452 acquisition directions](../real-photo-referents-v2/README.md). Place the pinned mask ZIP shards in `UPSTREAM/zips/`. `acquire.py` builds a bounded cache of Flickr source pages, Flickr renditions and Open Images archive JPEGs. `data/selection.jsonl` freezes the accepted acquisition subset. A new Flickr response can change its page hash even if the actual photo and license are equivalent.

```sh
V1=../real-photo-referents-v1/data
V2=../real-photo-referents-v2/data
USFWS=../real-photo-pilot-20261230/images
python -B acquire.py UPSTREAM "$V1/sources.jsonl" "$V2/sources.jsonl" CACHE candidate.jsonl
python -B pack.py UPSTREAM CACHE data/selection.jsonl "$V1/sources.jsonl" \
    "$V2/sources.jsonl" "$USFWS" review.json REBUILT gallery.jsonl
python -B verify.py data UPSTREAM "$V1/sources.jsonl" "$V2/sources.jsonl" "$USFWS"
python -B pilot_codec.py ../real-photo-point-authority-v1/pack.py "$V1" "$V2"
python -B dose.py data NATIVE_ENCODER TOKENIZER_DIR
```

For `NATIVE_ENCODER`, use the existing [C++ JSONL tokenizer helper](../../mixed-topic-27b/replay-memory-history-balanced-20270101/episodes/encode_native.cpp). These checks exercise data and codec fidelity only. No model was run.
