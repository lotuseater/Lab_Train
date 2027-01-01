# Diverse photographic history training extension

This train-only companion to [#501](https://github.com/lotuseater/Lab_Train/pull/501) and [#504](https://github.com/lotuseater/Lab_Train/pull/504) contributes 125 new licensed photos from 125 photographers. It adds 70 animal photographs, 37 photographs of manufactured objects and 18 photographs of buildings and towers. There are 57 reviewed visual categories across the collection. Animal examples include domestic pets, elephants, birds, reptiles and marine mammals. Manufactured examples include cameras, instruments, cookware and vehicles. Built structures include lighthouses, high-rises, a church and towers. In ambiguous cases the visual review uses a broader or corrected display label. Gold supervision is the instance mask, and category names are absent from model input.

This release uses one selected outline and one manually reviewed background point per photo. Background points are also checked against all aligned upstream masks for that photo. Each English or Ukrainian prompt asks about the first or second marked photo. A reciprocal pair preserves the question, distractors and final photograph while reversing the cue order. Its answers are one outline and one absence. The sham changes the color of the unrequested cue and leaves the label fixed. Withheld input removes both cue marks. All distractors come from the new train split, and the 64-gap sequences use 64 distinct distractor photos each.

| Coverage | Per gap view |
| --- | ---: |
| Independent worlds | 125 |
| Reciprocal pairs | 500 |
| English / Ukrainian rows | 500 / 500 |
| Outlined / absent rows | 500 / 500 |

Each gap has 85,824 serialized target tokens before EOS, including 3,500 absence tokens. Mean/minimum 48-grid mask IoU after restoration is .907/.735. Across 0, 8 and 64 intervening frames there are 3,000 rows from the same 125 source worlds. Group by photo ID when sampling. A final-only rule has a 50% row ceiling and cannot pass both members of a pair. These are static source views. The physical frame gap does not establish the deployed vision tower's retained image or token span.

## Split and provenance

Every frame in this pack derives from a train photograph. The prior fixed #501 held partition remains the evaluation set. The verifier checks exact source IDs, Flickr photo IDs, creator accounts and credited names, source and derivative hashes, and a 64-bit perceptual-distance floor against the pinned earlier photo corpora. This establishes disjointness within the audited Lab_Train photo releases. It cannot determine whether the public photos occurred in a foundation model's pretraining.

Candidate discovery uses Open Images validation annotations as upstream inputs. The derived Lab_Train split is independently train-only, with no rows or frame assets taken from the earlier Lab_Train held partitions. [SOURCE-SCREEN.json](SOURCE-SCREEN.json) pins the upstream indices and [ATTRIBUTION.md](ATTRIBUTION.md) credits each original photographer. The materializer checks the frozen Flickr license page and compares the Flickr rendition with the Open Images archive pixels. The packed source and mask tables record original and derivative checksums.

## Reproduction

Use the Open Images mask ZIPs and segmentation index in the #504 upstream layout. Keep the selected Open Images JPEGs, Flickr pages and licensed renditions in the #504 cache layout. The builder reads the frozen review selection. The qualification command reads the deployed `fe000e3e` tokenizer through the native encoder to count serialized answer tokens and performs CPU data checks only.

```sh
dir=candidates/photo-history-diverse-v1
tmp=$(mktemp -d)
python -B "$dir/extend.py" pack --repo . --zips UPSTREAM/zips --cache CACHE \
  --assets "$tmp/assets" --out "$tmp/data" --frames "$tmp/frames"
diff -qr "$dir/assets" "$tmp/assets"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/extend.py" verify --repo . --zips UPSTREAM/zips --assets "$tmp/assets" \
  --data "$tmp/data" --frames "$tmp/frames" --tokenizer TOKENIZER_DIR \
  --encoder NATIVE_ENCODER | cmp - "$dir/QUALIFICATION.json"
```

Model input is the ordered materialized images and question from `inputs.jsonl.gz`. Use the separate key for supervision and the controls file to materialize interventions. Keep all of those metadata fields and filenames out of the prompt.
