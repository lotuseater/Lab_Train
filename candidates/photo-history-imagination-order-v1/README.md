# Photo-history imagination: order and undo

This combines the actual licensed photo and image-history data with an internal
visual transformation. It adds no source photos, no fabricated pixels and no
new independent held worlds. Each input keeps the original marked-photo
sequence and clean final photo. It asks the model to retain which object the
first/second ring selected, imagine a copy of the final photo on a square grid,
then apply one of three explicit sequences: mirror horizontally then rotate 90°
clockwise; rotate then mirror; or mirror, rotate, then undo only the rotation.
The required output is the selected object's compact mask in the final
imagined state, or target_absent if the chosen ring pointed at background.
The imagined image itself is never supplied as input.

Training uses the original train partitions of #534 (95 worlds, gap 0), #513
(125 worlds, gap 8), and #501 (11 worlds, gap 8): 2,736 parent prompts become
8,208 bilingual rows on 231 independent source worlds. This is near the
initial 256-world target but not a new-world count. Held diagnostic uses only
#521's 65 independent held worlds (1,040 parent prompts, 3,120 derived rows).
None of #521 enters train. This derived held panel is not a new independent
confirmation source: it inherits the original image split. Keep #457 and
other independent tests separate.

There are 3,972 train and 1,560 held reciprocal positive/absence pairs with
identical final frame and question but different cue history. Every positive
parent mask changes between the two noncommutative operation orders (1,412
train, 520 held). The undo variant demands the actual resulting state.
Outputs retain original source mask occupancy count. The 48-grid codec is the
inherited source representation; transformations are exact on that grid, not
a new measurement of full-resolution segmentation fidelity.

## Verification

All 12 parent compressed input/key/frame index files were read at the pinned
Git revisions and matched blob IDs. All referenced frame IDs resolve in the
existing source frame tables; first two are marker frames, final is clean.
No frame hash or world ID overlaps the distinct train and held diagnostics.
The C++23 generator built with GCC 14.2 -O2 -Wall -Wextra -Werror, checked the
three sequential transforms against an independent direct coordinate mapping
for all 5,796 positive output masks, verified RLE reencoding and area, and
produced byte-identical text on a second run. Independent pair/row checks
passed. No actual model, pixel rendering or tokenizer run.

Source assets and original CC BY attribution remain in the exact parent
packs. Resolve frame_pack and frames through MANIFEST.json to the source
frame renderer; those fields are transport metadata and must not become
model-visible tokens. Never supply key.jsonl.gz, the original target mask,
gold coordinates or expected transformation results as model inputs.
Native needs a real joint picture/history/scene route, not a separate
scheduler. This corpus is a candidate, not a registered experiment.

Reproduction on a complete checkout (exact parent files as pinned):

    python3 prepare.py /path/to/Lab_Train data/MANIFEST.json /tmp/joint-photo-source
    g++ -std=c++23 -O2 -Wall -Wextra -Werror -I/path/to/probabilistic-learning-lab/tools/lab-native/include build.cpp -o /tmp/joint-photo-build
    /tmp/joint-photo-build /tmp/joint-photo-source /tmp/joint-photo-out
    python3 verify.py data

Compare regenerated uncompressed data to the checked gzip files. Source
input and gold are separate. Data-only result; no model quality claim.
