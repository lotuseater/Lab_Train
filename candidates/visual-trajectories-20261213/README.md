# Visual trajectories v1

An original synthetic training candidate for recognizing moving disks among
same-color plus signs. Each example asks for three numbers in frames. Measure
the duration of the first visible disk run, the entire gap, and the duration of
the second visible disk run. A run continues while at least one disk is visible.
Only post-occlusion pixels count. Hidden boundaries are outside this task.

## Load and verify

Run `node verify.cjs` in this folder. There are no dependencies outside Node.
The verifier checks the generator and five shard hashes, replays every scene,
recounts the targets from visible instance IDs, tests corrupted inputs and
checks distinct RGB clips. Pin the repository commit and manifest externally
for independent provenance. The files are non-chat JSON arrays.

```js
const load = require("./verify.cjs");
const {decode} = require("./trajectories.cjs");
for (const row of load()) {
  for (const clip of row.clips) {
    const {frames, map, target} = decode(row, clip);
    // Only frames goes to the sensor. map, clip.classes and target are supervision.
  }
}
```

Each RGB clip is an interleaved Uint8Array in time, row, column, channel order
with dimensions 18 × 32 × 32 × 3. The lossless representation stores one
base64 string per clip. Decode successive unsigned byte pairs as length then
value across the complete row-major time sequence. The visible plane contains
zero for background, 255 for the moving occluder, or a positive track ID.
The character at ID minus one in `classes` is D for disk or P for plus.
Later actors cover earlier ones. A shared foreground color and a deterministic
gray texture given by `rgb` reconstruct all frames. The occluder hides content
with the same gray texture. No ID, count or class is encoded as a separate color.

The plane, class string, phase, seed, condition, clip order, paired variant,
overlap and hidden pixel counts, visibility counts and timing are all labels or
metadata. Never feed them to a pixel predictor. Track IDs are local to a clip.
The target counts visible instances. The overlap field counts overwritten pixels
with multiplicity before the occluder. The hidden field counts newly covered
foreground pixels.

## Coverage and limits

Each of clear, crowd, edge, stripe and tiny contributes 12 independent groups.
Each group has two related clips with different targets but identical per-frame
visible object counts. There are 60 groups, 120 clips and 2,160 frames.
The actor turning and displacement rules, velocities, rotations and small
vocabulary are synthetic. Some actors share a schedule. Counts alone cannot
distinguish the training pairs, but there can be other shortcuts. Keep paired
variants together and separate scene programs, trajectories and seeds in any
evaluation. Check full RGB collisions and canonical component reuse separately.
Never treat this public material as blind evaluation data.

All scenes and labels are generated here with integer geometry. No imported
assets. External overlap and licensing decisions remain open. No selection,
packing, training admission or claim of real-video performance is implied.
