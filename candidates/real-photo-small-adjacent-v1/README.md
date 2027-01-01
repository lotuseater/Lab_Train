# Small adjacent objects in real photographs

Training-only supplement for BOARD 13727. Fourteen new CC BY 2.0 photos from distinct credited photographers contain two nearby instances with the same upstream class label. The minimum gap between the selected masks is at most 28 pixels in the released images, including touching and partially occluded neighbors. Each photo has a target smaller than 5% of the full image. The 28 retained Open Images masks include 21 such targets. Eleven photos also have a visually reviewed background point near the selected pair, at least the requested clearance from both original and reconstructed masks and clear of all checked Open Images mask annotations at that point.

The pack has 78 matched bilingual rows: 56 positive and 22 background. For a given photo and language the prompt and image stay fixed and only the anchor moves. The families are birds, flowers, tableware, fruit and farm animals. The contact sheets were reviewed for actual photos and mask placement, including narrow legs and other fine contours where present. The original human mask extents are retained, so this pack does not supply newly traced fine-contour ground truth.

Released source-mask bytes, compact 48×48 row-major RLE and both positive points were independently checked against the pinned Open Images masks. Full-resolution restored IoU is .867 mean and .744 minimum. Both points remain in the correct instance after the compact round trip and out of the alternative instance. The lossless inward-outline test preserves 3,840,828 non-stroke pixels exactly. Current held is frozen. All photos are original-source, photographer and exact-file disjoint from the three pinned point/referent predecessor releases; the minimum dHash distance to those releases and the earlier USFWS pilot is 18. The source manifest and attribution table name the archive and creator. This is a small focused supplement with no new model or held results.

## Native-compatible answer dose

On the deployed tokenizer `fe000e3e`, the compact JSON answers contain 5,002 positive and 154 background tokens (5,058 and 176 with one EOS per row). Positive answers have a 161-token maximum before EOS or input wrappers. The background controls make up 28.2% of rows and 3.36% of target tokens with EOS. These are corpus totals, not measured training exposure. Keep the existing equal-draw comparison of token-mean, square-root normalization and equal-example loss separate from data mixing. On the unchanged held panel, track same-photo both-correct, small-object IoU/boundary F1, background false selection and invalid/EOS outcomes. The answer-length audit does not qualify visual fit on a live trainer.

## Rebuild

Use Python 3.12, Pillow 13, NumPy and SciPy. The same pinned Open Images layout as [#467](../real-photo-point-authority-v2/README.md) is used, with the segmentation and human verification CSVs and the mask shards in `UPSTREAM/zips`. `selection.jsonl` pins the retained rights/acquisition records and manual background review. The cache contains `IMAGE_ID.html`, `IMAGE_ID.flickr.jpg` and `IMAGE_ID.jpg` from the two original sources. The [#467 acquisition helper](../real-photo-point-authority-v2/acquire.py) can populate it from the pinned entries. The build independently rechecks cached rights page hashes and matching photo content. Later Flickr page bytes may differ, so the rebuild requires the verified cache for exact reproduction.

```sh
dir=candidates/real-photo-small-adjacent-v1
tmp=$(mktemp -d)
python -B "$dir/build_pack.py" --repo . --zips UPSTREAM/zips --cache CACHE --pack --out "$tmp"
diff -qr "$dir/data" "$tmp"
python -B "$dir/verify_pack.py" --repo . --data "$tmp" --zips UPSTREAM/zips \
  --tokenizer TOKENIZER_DIR --encoder NATIVE_ENCODER | cmp - "$dir/QUALIFICATION.json"
```
