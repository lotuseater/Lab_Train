# Visual run timing v1

An original synthetic **training candidate** for learning a foreground sensor and reading
durations from RGB sequences. No imported media, texts or model outputs. The source is
`pixels.py` pinned in [manifest.json](manifest.json). Pin this folder's repository commit
and verify the payload before use. The repository owner retains decisions about licensing,
selection, external reuse and training admission. No blind evaluation data or selected pack
changes are included. External overlap has not been cleared.

## Use

Run from this directory with Python 3.12 and NumPy 2.3.5 on Linux. No network, model or
image libraries are needed. Verification rebuilds the candidate and checks every byte of
both files, including the generator hash. To regenerate in an empty directory, copy
`pixels.py` there and run `python pixels.py --write`.

```sh
python pixels.py
python -m unittest -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python sensor.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python sensor.py --followup
```

```python
import pixels
for scene in pixels.load():
    for rgb, target in pixels.examples(scene):
        assert rgb.shape == (24, 24, 24, 3)  # time, height, width, RGB uint8
        first, gap, second = target
```

The 128 JSONL lines are paired scenes, each with two clips and a shared bank of
three frames. The background is palette entry zero. Each base64 mask is 72 bytes
after decoding, row-major, most significant bit first, with set pixels using entry
one. Bank index zero is empty. Indices one and two select the two masks. A clip's
`order` expands this bank. Targets count the two maximal visible disk runs and all
frames strictly between them, including plus signs. English and Ukrainian prompts
are optional renderings of one task. Use **only expanded pixels** and the optional
prompt for prediction. The group ID, generator state, masks, bank indices, size
and clipping flags are metadata. The one-based `disk_index` is auxiliary sensor
supervision. Keep that and all targets out of inputs.

## Controls and limits

Swap disk and plus at fixed color, visible area, per-tick foreground count and RGB
frame multiset. All three answers change. There are 32 groups in each size ×
right-edge clipping cell. One tiny case with identical pixels was replaced within
its cell as recorded in the manifest. There are 256 distinct decoded clips but
only 242 bank-index sequences and 232 distinct foreground silhouettes after tight
crop and square symmetries. No canonical silhouette has conflicting labels here.
Never use random clip splits. Keep pairs and translations together, check for
silhouette and schedule reuse and build independent evaluation programs. Neither
active ticks nor a bag of frames alone can solve both members of a pair.

## Local diagnostic

`sensor.py` fits unit-penalty ridge sensors on the exported training bank, one
disk and one plus per group. Grid uses 64 nearest samples and a bias. Compact
uses a bias, normalized inertia and a normalized count of absent convex-hull
lattice points. Hull alone tests whether the count is zero. Foreground extraction
assumes a saturated shape on gray. The public diagnostic directly rasterizes
plus signs with varying width, removes equal-area matching, varies texture and hue,
replaces ABAB with ABBA, and retains ambiguous pixels. These public probes
are development aids. They cannot establish blind, language or real-video quality.

Default and follow-up use separate sets of three seeds. Within each seed the same
48 geometry draws are reused across five conditions. Each condition reports how
many of the 48 pairs got both complete triples right. Do not pool conditions as
independent scenes. `invalid` means the decoder failed to find two runs. Other
errors are valid-looking wrong answers. `novel` counts successes after removing
pairs where either shape matches a canonical training silhouette. Its denominator
is 48 minus `train_overlap`. Identical shapes remain in the full denominator.

The follow-up also ranks the two foreground bank entries, assuming exactly one of
each class. This extra information is unavailable in open-world video. Rank grid
compares fitted scores. Rank inertia minimizes normalized second moment. Rank hull
minimizes missing points then inertia. Relative does the same after splitting at
empty columns for vertical occlusion. Ties abstain. The matched ranking controls
are exploratory ablations. Gain and loss compare with thresholded grid, while
`*_to_relative` and `*_over_relative` count paired disagreements versus relative.
Cost includes one detection per bank entry and both decodes, excluding rendering,
I/O and training. Peak RSS covers the entire process. Single-thread timings are
diagnostic and depend on hardware.
