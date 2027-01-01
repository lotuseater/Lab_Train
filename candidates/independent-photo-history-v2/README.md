# Independent photographic history training extension

This train-only extension of [Lab_Train #501](https://github.com/lotuseater/Lab_Train/pull/501) adds 66 photos from 66 creators across eight everyday scene families. Each accepted photograph has two human-annotated instances of the same class. Each source and creator is unique within this release and passes source-overlap checks against the pinned earlier photo banks, including the #501 held worlds. The release includes the redistributable photos, aligned masks, review selections and photographer credits. The source-screen receipt records the automated and manual selection stages. There are no held records or distractors from held worlds in this release. Use the original #501 held set for a fixed evaluation.

Each English and Ukrainian question asks for the object indicated by the first or second marked frame. A reciprocal pair changes only the order of the two marked frames. Its final photo, question, distractors and frame count are identical, and its answer changes. The withheld variant removes both marks. The donored variant swaps the cue order. The sham variant recolors only the unrequested mark and preserves the correct answer. A deterministic final-only rule can solve at most half the rows and zero complete pairs. In each 64-gap example, all 64 distractors are from distinct training photos other than the target photograph.

## Measured coverage

| Coverage | Per gap view |
| --- | ---: |
| Independent train worlds | 66 |
| Reciprocal pairs | 504 |
| English / Ukrainian rows | 504 / 504 |
| Outlined / absent rows | 768 / 240 |
| Target tokens, English / Ukrainian | 42,782 / 42,782 |
| Total target tokens, with one EOS per row | 86,572 |

The 66 worlds contribute 132 instance masks and 30 independently reviewed background points. Grid restoration IoU is .878 mean and .736 minimum. The largest answer is 348 tokens before EOS. All three gap views together have 3,024 rows from the same 66 worlds. The earlier #501 evaluation split is byte-identical.

## Training and evaluation

Keep the source world as the sampling group. Gap length, language, cue order and ordinal are repeated views. For a matched comparison, reuse the same sampling schedule and ordinary EN/UK/math replay in both arms. Use `data/train/gap-N/inputs.jsonl.gz` for model-facing questions and opaque frame IDs, materialized in the scratch frame directory. Use only requested images and question as model input. `key.jsonl.gz` supplies supervision and `controls.jsonl.gz` supplies interventions. Never expose filenames, the key or control metadata to the model. Keep both examples of a reciprocal pair together for complete-pair scoring. Track absence false positives, source-group metrics and target tokens in the sampled mix.

The marked inputs are ordered static photographs. Distinct distractors establish physical sequence length. They do not establish the vision tower's effective token span or whether a production path can still see the first two images. Native readout requires its own visibility qualification. This release adds training data and does not start a model run.

## Reproduce and verify

Use the same pinned [Open Images](https://storage.googleapis.com/openimages/web/download.html) inputs as the earlier photo releases. Keep the Open Images JPEG, frozen Flickr source page and original Flickr rendition per selected image in the #501 cache layout. Put `seg.csv` beside the upstream `zips` directory. The photo rights, source checksums and mask provenance are recorded in `selection.jsonl` and `assets`. Attribution is in [ATTRIBUTION.md](ATTRIBUTION.md).

```sh
dir=candidates/independent-photo-history-v2
tmp=$(mktemp -d)
python -B "$dir/extend.py" pack --repo . --zips UPSTREAM/zips --cache CACHE \
  --assets "$tmp/assets" --out "$tmp/data" --frames "$tmp/frames"
diff -qr "$dir/assets" "$tmp/assets"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/extend.py" verify --repo . --zips UPSTREAM/zips --assets "$tmp/assets" \
  --data "$tmp/data" --frames "$tmp/frames" --tokenizer TOKENIZER_DIR \
  --encoder NATIVE_ENCODER | cmp - "$dir/QUALIFICATION.json"
```

The verifier rederives the answers from marker pixels and the aligned instance masks, checks the interventions, confirms split provenance, measures mask codec IoU and counts answer tokens using the deployed `fe000e3e` tokenizer. Counts exclude visual and prompt tokens. `acquire_extension.py` can replay candidate discovery. Regeneration of published rows reads the frozen, manually reviewed selection.
