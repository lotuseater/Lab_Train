# Larger licensed photo outlines

Train and held extension to [Lab_Train #450](https://github.com/lotuseater/Lab_Train/pull/450). It adds 158 new source photographs from distinct creators, including 54 cats, 32 dogs, 26 birds, 26 flower scenes and 20 coffee-cup scenes. Train has 108 photos and held has 50. Creator buckets are assigned before selection. Exact IDs, source bytes, account identities and near-image dHashes were screened across both splits and against #450 and the earlier USFWS pilot. Both new splits come from the Open Images validation acquisition pool. Keep held images, questions and keys out of supervised training. An external model's pretraining exposure to these photos is unknown.

The source-page rights check reads the Flickr ImageObject for the exact photo, verifies CC BY 2.0 for a still photo, and checks the Flickr and Open Images renditions for visual and aspect-ratio agreement. [Attribution](ATTRIBUTION.md) links each creator's original. Images were resized without stretching, to 448 pixels on the long edge. Open Images annotations are CC BY 4.0. Prompts are CC0. [Open Images license terms](https://storage.googleapis.com/openimages/web/factsfigures.html)

## Inputs and masks

| Split | Photos | EN / UK rows | Outlined | Ambiguous | Absent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 108 | 151 / 151 | 234 | 14 | 54 |
| Held | 50 | 64 / 64 | 106 | 4 | 18 |


Each positive uses an independently annotated human instance mask, matched to a positive human image label. The point is specified in the prompt in a 0–1000 image grid, measured from the left and top in the packaged PNG. It lies inside the gold instance and outside other supplied target masks. Two-target photos also yield an ambiguous class-only prompt. An absent-target prompt uses the same point format as positives and requires an explicit human-verified negative image label. The tree-absence subset is tabulated separately because the positive tree masks are in #450. Use #450's unchanged no-point conditions for unassisted grounding. This larger shard primarily tests point-guided referent selection and contours.

Feed only the image and prompt. Keep `key.jsonl`, `targets.jsonl`, mask names, annotations and provenance out of the model input, including during held inference. For evaluation report mask IoU and boundary F1 for outlined targets plus wrong-instance, ambiguous and absent outcomes separately. Cluster by source photo and show per-category results. Preserve source pixels outside the predicted stroke; the golden renderer uses a two-pixel inward stroke. Retain source attribution with derivative images.

A contact-sheet review screened confusing depictions, mislabeled objects and visibly bad mask transfers. `visual_exclusions.json` records those rejects. The packaged masks preserve the remaining original segmentation boundaries after nearest-neighbor projection. There is no second fine-boundary redraw for every instance. The package increases independent scenes for a staged evaluation and learning curve. There are no 9B performance or training-volume claims.

## Rebuild and test

Use Python 3.12, Pillow 13.0.0 and NumPy 2.3.5. Acquire the source CSVs named in `data/MANIFEST.json` from Open Images. Use the validation rotation metadata as `images.csv`, the validation segmentation CSV as `seg.csv`, and validation human image labels as `labels.csv`. Archive mask ZIPs under `zips/HEX.zip`. The following URLs are pinned by content digests in the manifest. [Photo rights metadata](https://storage.googleapis.com/openimages/2018_04/validation/validation-images-with-rotation.csv), [segmentation table](https://storage.googleapis.com/openimages/v5/validation-annotations-object-segmentation.csv), [human image labels](https://storage.googleapis.com/openimages/v5/validation-annotations-human-imagelabels-boxable.csv), [mask archives](https://storage.googleapis.com/openimages/web/download_v7.html)

`acquire.py UPSTREAM ../real-photo-referents-v1/data CACHE pool.jsonl` fills a bounded cache and captures source-page qualification. `data/selection.jsonl` is the frozen accepted subset of that acquisition receipt. `pack.py UPSTREAM ../real-photo-referents-v1/data ../real-photo-pilot-20261230/images CACHE data/selection.jsonl NEW_DATA` rebuilds the images, masks and row files from exact acquisition inputs. A fresh Flickr response can change the page digest even when its photo and rights still match.

Run the independent verifier against the published package and source metadata.

```sh
python -B verify.py data ../real-photo-referents-v1/data ../real-photo-pilot-20261230/images UPSTREAM
```

The verifier checks the accepted receipt, exact upstream mask and label references, language-paired rows, disjoint splits, reference points and all protected pixels after PNG round trip. Outputs in the audit receipt were generated with CPU only.
