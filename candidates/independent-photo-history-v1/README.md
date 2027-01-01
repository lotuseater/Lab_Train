# Independent photographic history controls

BOARD 13748. A source-disjoint companion to the #492 smoke. Eighteen new licensed civilian photographs span six visual categories, with creators and original photo IDs unique across the 11 train and seven held worlds. The builder screens out previously released #450/#452/#467/#493 photos and the public-domain pilot. Each photo has two human instance masks, and 13 photos also have a visually selected background point checked against the upstream mask annotations. The same lossless 448×448 letterbox transform aligns photo, anchor and full-resolution mask. Final-grid 48×48 codec mean/min restored IoU is .895/.769.

## Evidence required by the question

Each pair sees two earlier marked photographs in opposite order. The question asks for the referent indicated by the first or second mark. Final photo, question, intervening images and total length agree within a pair. Gold switches between individual masks or between a mask and absence. The answer refers to the full final letterbox. Every pair has both order directions. There is no coordinate text or semantic target tag in the model-facing input. A deterministic final-only answer has a 50% ceiling within these conflicting pairs and cannot pass a complete pair.

At each gap (0, 8 or 64 intervening frames), the train split contains 216 EN/UK rows (108 pairs, 64 absence rows) and held contains 136 (68 pairs, 40 absence rows). Gaps, translations and cue orders are repeated views of the same source worlds. Longer gaps repeat unmarked distractors from that split. This is an ordered static-photo diagnostic. Frame count has not been qualified as retained Native visibility, effective token distance or independent clips.

`data/SPLIT/gap-N/inputs.jsonl.gz` is the only model-facing sequence file. Resolve its frame IDs from the deterministic scratch frame materialization. Start each example in a fresh session and feed only the ordered images and question, without filenames or metadata in the model prompt. `key.jsonl.gz` contains answer/mask and evaluation metadata. `controls.jsonl.gz` supplies withheld and sham frame lists and an opaque reciprocal donor ID:
- Withheld uses the original unmarked photo in both cue slots, preserving frame count, suffix and question.
- Donor uses the opposite-order member of the exact pair as its input. The desired output changes.
- Sham changes only the marker color in the unrequested cue. The selected cue, suffix, marker pixel footprint and correct answer stay fixed.

The standalone verifier recovers each cue's geometric center from the changed pixels, checks the requested ordinal and expected full mask, restores every compact mask, and validates physical suffix equality, reciprocal donor exchange, absence and sham invariance. It also verifies both splits only use their own source/distractor photos.

## Existing Perception Test question audit

The pinned frame-question pack is separate from this corpus. The nominal train/validation asset sets cover 240/60 videos. Actual questions touch 240/59. Only 502/2,654 train and 274/1,882 validation rows list two frames (moved_most and gone); every other row lists one. Grouping by exact final-frame Git blob, normalized question and ordered options finds zero groups with conflicting answers in either split. This is a collision audit on the actual corpus, not empirical visual accuracy or proof that two-frame tasks can generally be solved from one frame. No gap-based claim transfers from those rows. See PERCEPTION-AUDIT.json for immutable split hashes and counts.

## Measured dose and matched follow-up

The deployed `fe000e3e` tokenizer counts 17,268 history-dependent target tokens per train gap view (17,484 with one EOS per row) and 10,292 held (10,428 with one EOS), with 243/177-token largest train/held answers. These are corpus counts, excluding visual and prompt tokens. Count sampled history-dependent tokens, unique source worlds, cue visibility and observed span explicitly. A three-gap concatenation does not create three times as many independent worlds.

After fresh saved C, qualify the exact visual-session path on a read-only run before an all-host 2B comparison. Verify that discarded marks are outside the direct image/token window in the long condition and are retained only by the tested memory path. Start the two saved ON/OFF runs from identical weights and use identical ordered pixels, questions, draw schedule, optimizer settings and ordinary EN/UK/math replay. A first matched training comparison can use at least 2,000 updates after adding sufficient independent licensed training worlds. This small panel alone is an engineering and fixed-weight diagnostic. Retain both checkpoints. Report complete reciprocal pairs, IoU/boundary F1, absent false positives, latency, peak VRAM and ordinary retention by source world. Run own/withheld/donor/sham with fixed visibility and compare complete free generations. Advance to 9B only after a causal, compatible gain under the matched 2B setup. No run or runtime change is part of this pack.

## Reproduce

Source attribution is in ATTRIBUTION.md and the asset sources table. The input cache has the original Open Images JPEG, frozen Flickr page and Flickr rendition for each selected row (same format as [#467](../real-photo-point-authority-v2/README.md)). Open Images mask ZIPs and segmentation CSV are in the corresponding upstream layout. Git access to the pinned predecessor trees is needed for the overlap audit.

```sh
dir=candidates/independent-photo-history-v1
tmp=$(mktemp -d)
python -B "$dir/audit_perception.py" --repo . | cmp - "$dir/PERCEPTION-AUDIT.json"
python -B "$dir/pack_photos.py" --repo . --zips UPSTREAM/zips --cache CACHE --out "$tmp/assets"
diff -qr "$dir/assets" "$tmp/assets"
python -B "$dir/build_sequences.py" --assets "$tmp/assets" --out "$tmp/data" --frames "$tmp/frames"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/verify.py" --repo . --assets "$tmp/assets" --data "$tmp/data" --frames "$tmp/frames" \
  --zips UPSTREAM/zips --tokenizer TOKENIZER_DIR --encoder NATIVE_ENCODER | cmp - "$dir/QUALIFICATION.json"
```
