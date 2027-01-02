# Two foregrounds: real photo history plus imagination (train-only)

The compact #568 training bank contains only three true two-foreground worlds;
most reciprocal pairs select a foreground object versus background. This
augmentation reuses the **33 training photos** and 66 distinct human instance
masks from [#467](https://github.com/lotuseater/Lab_Train/pull/467), pinned at
`934943c705f48eda573c00b12cb4cb4b10bc3d60`. These are real licensed photos, not
composites or newly acquired independent photos. All 14 original #467 held
worlds are untouched. No new held panel or model accuracy claim.

Each scene has two marker frames and the same unmarked final photo. For both
English and Ukrainian, both requested ordinals, all three existing imagination
operation sequences and reciprocal marker order, it asks for the selected
object on the final imagined 64×64 grid. The correct answer changes with the
selected history even though the final photo and question are identical.
There are 792 train rows, 396 reciprocal pairs, 33 worlds and 99 frame
identities. Every answer is positive; retain foreground/absence examples in
the existing mix. Source attribution and original data are preserved in #467
and `source-audit.jsonl.gz`.

The image is letterboxed (never distorted), marker centers are converted from
the exact original normalized point convention, and full masks are padded
before 64-grid BOX thresholding. All 66 anchors remain on the correct mask
and outside the alternative, compact/restored IoU mean .89649, min .75140.
Both operation orders differ for each mask; both targets remain distinct in
every arm. A second build was byte-identical, all 792 labels and 396 pairs
passed the independent C++23 direct-coordinate oracle, and a deliberately
wrong-instance label was rejected. An independent pixel audit verified the 33
clean frames retain the original photo exactly and all 66 marker edits remain
inside the 17×17 marker box without modifying the anchor pixel.

Against the actual #501/#513/#521/#534/#566 source inventories and original
#467 held sources there were no photo, creator, credit, Flickr ID, archive,
Flickr bytes, encoded image, or near-image (dHash distance <10) conflicts.
This is a reuse of previously audited real data, not a claim of newly sourced
independence from every historical experiment. Keep all held data out of train.

## Reproduction

Use the pinned #467 data directory for `SRC`. Supply precisely these source
inventories as `PRIOR/<number>.jsonl` (exact SHA256s enforced in build.py):

| PR | merge pin | path in Lab_Train |
|---|---|---|
| 501 | 248b2368172ac0a7380a6937618c6771c6747570 | candidates/independent-photo-history-v1/assets/sources.jsonl |
| 513 | 5d5b2b9e75744ca80a109275f5f1f7d69d7007ca | candidates/photo-history-diverse-v1/assets/sources.jsonl |
| 521 | 614b990d4747e89b8b1ddf48aff3764d58b9e137 | candidates/photo-coordinate-control-v1/assets/sources.jsonl |
| 534 | b360396fae00f6dcd27a3a8e0a15bb0f57fc5836 | candidates/photo-hard-edge-train-v1/assets/sources.jsonl |
| 566 | 0c3bc2853e978534b9a03648ffac3f2c67edaa71 | candidates/real-photo-semantic-rle-v1/data/sources.jsonl |

```sh
python build.py "$SRC" "$PRIOR" /tmp/dual-photo-build
mkdir /tmp/dual-photo-audit
for f in /tmp/dual-photo-build/*.jsonl.gz; do
    gzip -dc "$f" > "/tmp/dual-photo-audit/$(basename "$f" .gz)"
done
g++ -std=c++23 -O2 -Wall -Wextra -Werror \
    -I/path/to/probabilistic-learning-lab/tools/lab-native/include verify.cpp -o /tmp/dual-photo-verify
/tmp/dual-photo-verify /tmp/dual-photo-audit
python verify_pixels.py "$SRC" /tmp/dual-photo-build
```

Generated PNGs are not duplicated in Git: their full PNG and decoded RGB
hashes are recorded in the frame table and renderer produces actual files.
Inputs have only ID, frame references and natural prompt. Key and provenance
must never be model-visible. This is a data candidate; Native integration,
tokenizer length checks (especially 64-grid answer cap), actual fit, and
training remain separate. Do not replace existing #568 held panels. At the
proposed 20% static dose, a 2,000-update x2 history/static curriculum cannot
cover all 3,564 history rows once; 2,228+ updates (or adjusted mix) is the
minimum exposure target, before any extra repeats.
