# Coordinate-free semantic photo outlines, 64×64

This is a deterministic conversion of Lab_Train #450 (original 19 photos) and
#455 coordinate-free prompts on #452 photos. It adds **no new source images or
held worlds**. The new pack has 268 train rows (160 outlined, 82 absent,
26 ambiguous), 188 held rows (130 outlined, 44 absent, 14 ambiguous), 85/59
independent source photos and 144 distinct creators. All selected PNG images
are reused as exact Git blobs from the accepted source packs. The source
metadata and original licenses, creator and attribution links are preserved.
The corresponding full masks remain in their original source packs.

Model input has exactly id, image and prompt, with no locational point injected.
Photo coordinates may be described naturally (left, right, upper branch). The
only appended instruction describes the output JSON format, equally in both
languages. The result mask is relative to the original photo, excluding padding.
The labels remain separate, preserving ambiguity and absence.

All 145 independent masks were fetched at the exact merged source revisions,
and each SHA256 and Git blob SHA1 matched. Box downsampling and nearest
restoration at 48×48 gave mean/min IoU .91937/.69796; 64×64 gave
.93696/.75566, with all 145 above .72 and nonempty, so we chose 64. Positive
labels are duplicated only by the existing bilingual rows. Independent C++23
verification of total RLE lengths and nonempty foreground passed 456/456 rows
(290 positives, 166 nonpositives) under GCC 14.2 with strict warnings. The data
generator validated exact row/label/photo joins, normalized source image sizes,
and creator/image SHA train-held separation. No image was regenerated or
recompressed. This is data and codec evidence, not a model or tokenizer test.
Source PNG bytes weren't downloaded again: the new tree reuses the exact prior
Git objects, and Native must verify image SHA256/dimensions at load.

Preparation from a complete local Lab_Train checkout containing the three
pinned source packs:

    python3 prepare_source.py /path/to/Lab_Train /tmp/semantic-rebuild
    python3 pack.py /tmp/semantic-rebuild
    g++ -std=c++23 -O2 -Wall -Wextra -Werror verify.cpp -o /tmp/verify-semantic
    cat /tmp/semantic-rebuild/out/{train,held}/targets.jsonl | python3 -c 'import sys,json; [print(r["id"],r["answer"]["status"],*r["answer"].get("runs",[])) for r in map(json.loads,sys.stdin)]' | /tmp/verify-semantic

The generated metadata is in the output folder; ASSET-SOURCE.jsonl records the
exact origin of each image. PNGs can be copied byte-for-byte from those origins.
MANIFEST.json uses semantic-referent-64-rle-v1. Native support requires the
separate coordinate-free loader PR #6669 in probabilistic-learning-lab plus a new
explicit pin, tokenizer/answer-cap audit, and the actual image-conditioned 9B+
route. This pack must not be used to tune against its held rows or mistaken for
a new independent evaluation set if the original #450/#455 held has been used.
