# Held-only two-foreground visual memory and imagination

Counterpart to [#570](https://github.com/lotuseater/Lab_Train/pull/570).
The existing #568/#569 held worlds contrast foreground against absence, not
two selectable real objects. This panel tests the latter with **14 held
photos from #467, 28 original human instance masks**, seven photo families.
It does not change any training row, prior held panel, or Native fit request.
These are reused protected held sources, not new acquisitions.

* 336 EN/UK rows, 168 reciprocal cue-order pairs, both requested ordinals
  and three noncommuting/undo scene operation variants. 42 actual frame
  identities, all originally licensed CC BY 2.0.
* Matched 3- and 11-frame views: each world uses eight different other
  held clean photos as distractors; each distractor is used in eight worlds.
  The same IDs, answers, prompts, markers and final photos are preserved.
* For each short and long row, no-history, first-marker-only and
  second-marker-only controls keep frame count, final photo, prompt and
  (for long) distractors identical; a hidden marker is replaced by that
  world's unmarked photo. These are evaluation interventions, not
  additional supervised examples.

The #467 held split is separate by source, creator, credit, Flickr ID,
content and near-image signature (dHash distance >=10) from all original
#467 train (including #570), #501/#513/#521/#534/#566 inventories. All 47
source metadata/image/mask files were verified at the pinned original
manifest and all 28 mask anchors select their own instance, not the other.
The 64-grid restored mask IoU was .920105 mean and .792793 minimum.
Both transforms differ, the paired targets remain distinct, and no labels
or target metadata are supplied to the model. The exact original photo
pixels were retained in all 14 clean frames; all 28 cue edits were verified
local. The C++23 direct-coordinate and cue audit passed all 336 rows and
168 pairs, including gap8 and six ablations per row, and refused a corrupted
cue. A second render was byte-identical. Source attribution is preserved
in the original assets and `source-audit.jsonl.gz`.

## Qualification metrics

Use actual raw generated responses only. The supplied strict C++23 scorer
accepts JSONL `{id, answer}` where answer is the object or raw JSON response
string. Invalid/missing model answers count wrong; unknown or duplicate IDs
are protocol errors. Score each intervention independently against the same
sealed keys. Report correct-target IoU and wrong-instance IoU, positive
selection margin, both-answers-correct reciprocal pairs, and all-24-correct
worlds. A row is correct when correct-target IoU >= .5 and strictly greater
than the other target's IoU. Equal overlaps are not correct. Never judge
imagination from overall IoU or absence recognition alone.

CPU scorer controls: exact gold 336/336 rows, 168/168 pairs; exchanged
targets 0/336, 0/168; identical gold response on both members 168/336,
0/168; invalid/empty answers 0/336. Oracle vs other mean IoU .001625;
no actual model has been evaluated on this panel.

## Reproduction

Use the #570 README's exact #467 source and five historical inventory
paths and pins. The builder imports the sibling #570 build.py (its SHA256
is checked); a pinned copy as base-build.py is supported for isolated
reproduction. Build renders the 42 PNGs, not duplicated in Git.

```sh
python build_held.py "$SRC" "$PRIOR" /tmp/dual-held-build
mkdir /tmp/dual-held-audit
for f in /tmp/dual-held-build/*.jsonl.gz; do
    gzip -dc "$f" > "/tmp/dual-held-audit/$(basename "$f" .gz)"
done
g++ -std=c++23 -O2 -Wall -Wextra -Werror \
    -I/path/to/probabilistic-learning-lab/tools/lab-native/include verify.cpp -o /tmp/dual-held-verify
/tmp/dual-held-verify /tmp/dual-held-audit
g++ -std=c++23 -O2 -Wall -Wextra -Werror \
    -I/path/to/probabilistic-learning-lab/tools/lab-native/include score.cpp -o /tmp/dual-held-score
/tmp/dual-held-score /tmp/dual-held-audit/held-key.jsonl ACTUAL_PREDICTIONS.jsonl
python ../dual-foreground-photo-history-imagination-v1/verify_pixels.py "$SRC" /tmp/dual-held-build
```

This candidate is data/evaluation only. Native read-only evaluation,
actual tokenizer cap and whole-host model qualification are separate.
