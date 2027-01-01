# Are frozen spatial features useful for remembered photo selections?

This is a public CPU component test. It trains small mask and foreground
heads. It does not train a language model, execute Combined, or change a
default. All processed photos come from training splits. The official held panels
stay outside this test.

## Reproduce

Use Python 3.12, torch 2.9.1+cpu, torchvision 0.24.1+cpu, Pillow 13 and
transformers 5.5.0 with network access to the public model revisions in
the scripts. From this directory run

```sh
python3 photo-history.py /tmp/ordered-photo --gap 0
python3 patch-memory-ablation.py /tmp/ordered-photo dino
python3 patch-memory-ablation.py /tmp/ordered-photo qwen
python3 photo-token-fifo.py
```

The directory must be new. Each command emits JSON lines. The [results](patch-memory-results.json)
file contains the observations and timing for each setting. The models
are [DINOv2-small](https://huggingface.co/facebook/dinov2-small) and
[Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B). No model weights
are included. See [original credits](ATTRIBUTION.md),
[small photos](../real-photo-small-adjacent-v1/ATTRIBUTION.md) and
[transfer photographs](../independent-photo-history-v1/ATTRIBUTION.md).

## Design and limits

- Use the same explicit two-marker observation and first/second keyword
  routing as the [earlier experiment](PHOTO-MEMORY-PROBE.md). Feed RGB, the
  recovered marker and two radial maps to every head. A missing cue
  removes the radial features. Keep KLT off.
- Each encoder sees the unmarked image once per source resized to 448².
  DINO uses blocks 4/8/12 at 32². Qwen uses blocks 8/16 averaged within
  2×2 merge groups and the final projected features at 14². Qwen block
  features are zero-padded to the projected width only for batching.
  Three cosine-similarity maps compare patches with the interpolated
  feature at the same supplied point. Wrong features come from the next
  distinct photo in sorted order within the evaluation panel. RGB,
  marker, question and reference contrast stay fixed.
- For each seed (17 and 29) and each combination of local colour difference,
  frozen feature maps and inverse square-root area scaling of pixel BCE,
  use identical initial weights, shapes and 300 updates of eight draws.
  The segmentation loss includes soft Dice and applies only to positives.
  The separate classifier sees pooled local and global summaries. Its BCE
  positive weight is 0.30. Apply or bypass its zero-logit cutoff to the same
  predicted masks. This isolates the cutoff from mask training. Area scaling
  here is unrelated to token weighting in Native.
- Fit 25 photos from #492. Ordered development uses eight other photos
  (cats and farm animals, 128 rows, 64 pairs, 32 background rows).
  Static development uses #493 (14 photos, 28 positives, 21 small,
  11 background). Transfer uses the 11 additional train photos of #501
  (216 rows, 108 pairs, 64 background) without fitting to them. Ordered
  evaluation uses positive IoU averaged within each photo then across photos
  on the 48² grid. Pair success requires both positives to reach 0.5 IoU
  and beat the alternative when both are present. A background answer
  must be empty. On #493 evaluate original masks and three-pixel Euclidean
  boundary F1. Pair counts include repeated prompts and translations.
- The opposite-order donor is the same final photo with the other marker.
  The #501 sham changes only the unrequested mark. Its selected map must
  match exactly. This is a deterministic input equality check. It does
  not establish learned routing. Mask training and scoring use gap zero.
  Other gaps are used for input visibility only.
- Timing is CPU wall time for an encoder pass over final photos after
  weight loading and for each head fit. It excludes serving, language
  decoding and GPU costs. Values from different runners should not be
  used as precise latency comparisons.

## Qwen visibility on #501 training sources

Measured with the public 2B chat template, thinking disabled and one image slot per frame. Hash each preprocessed frame individually and match every frame position in the batched sequence for one representative per language and ordinal per gap. All 216 rows per gap resolve to the same verified frame bank. For every pair compare the two marked images after the BF16 vision merger. A nonzero difference tests distinguishability only. The suffix columns count retained tokens from each of the first two images under a hypothetical last-N-token policy, before any answer tokens.

| Gap | Prompt tokens | Last 2048 | Last 4096 | Last 8192 | Last 16384 |
|---|---|---|---|---|---|
| 0 | 663–696 | 196 / 196 | 196 / 196 | 196 / 196 | 196 / 196 |
| 8 | 2247–2280 | 0–1 / 166–196 | 196 / 196 | 196 / 196 | 196 / 196 |
| 64 | 13335–13368 | 0 / 0 | 0 / 0 | 0 / 0 | 196 / 196 |

The 71 #501 train frame hashes stayed distinct after preprocessing.
The minimum pairwise maximum absolute difference across the two marked
merger outputs in each trial was 2.046875. Each prompt fits the configured
262,144 tokens. At gap 64, a full prompt gives direct access to both cues.
A last-8,192-only control has neither cue. Gap 8 at 2,048 is asymmetric
and cannot serve as a clean no-history control.

The FIFO script explicitly stores token ownership tags in a bounded
queue. It checks hashes, cue reversals and sham/withheld frames on
both #501 and the [#504 training extension](../independent-photo-history-v2/README.md).
Both packs agreed on all 24 layouts and four window lengths, with all 196 final tokens retained. The 390 #504 training frames also remained distinct after preprocessing. This tests suffix retention without allocating K/V. The processor test
covers #504, the tower and decoder experiments use #501. No Native
cache policy can be inferred from tag eviction. Native at 56bb790d
builds a different video-token and timestamp sequence in PictureStream.
It expects choices for clip rows. VideoMemorySession can also skip
unchanged frames, so qualification there needs per-frame sent counts,
evictions and actual answer readback.


## Factorial averages

Each line averages both seeds, colour on/off and area weighting on/off. Count columns are mean counts per run. The RGB control omits patch maps. “Other” keeps all RGB features and the marker fixed, replacing only patch maps.

### Ordered selection on #492

| Input | Gate | IoU | Other | Pairs /64 | False /32 |
|---|---|---|---|---|---|
| RGB | no | 0.4041 | 0.4041 | 0.5 | 32 |
| RGB | yes | 0.1815 | 0.1815 | 2 | 6 |
| DINO | no | 0.4362 | 0.3368 | 0 | 32 |
| DINO | yes | 0.3786 | 0.2042 | 8 | 12 |
| Qwen | no | 0.3956 | 0.3697 | 1 | 32 |
| Qwen | yes | 0.3059 | 0.2843 | 3.5 | 20 |

### Transfer to #501 training sources

| Input | Gate | IoU | Other | Pairs /108 | False /64 |
|---|---|---|---|---|---|
| RGB | no | 0.4564 | 0.4564 | 9.5 | 64 |
| RGB | yes | 0.3195 | 0.3195 | 11.5 | 16 |
| DINO | no | 0.5255 | 0.3812 | 14.5 | 64 |
| DINO | yes | 0.4972 | 0.2898 | 37.5 | 28 |
| Qwen | no | 0.4641 | 0.4349 | 10.5 | 64 |
| Qwen | yes | 0.4246 | 0.3524 | 22 | 30 |

### Static selection on #493

| Input | Gate | IoU | Other | Small IoU | Small F1 | False /11 |
|---|---|---|---|---|---|---|
| RGB | no | 0.4699 | 0.4699 | 0.4183 | 0.1614 | 11 |
| RGB | yes | 0.3381 | 0.3381 | 0.314 | 0.1109 | 4.25 |
| DINO | no | 0.4972 | 0.4019 | 0.4585 | 0.208 | 11 |
| DINO | yes | 0.4346 | 0.2518 | 0.4359 | 0.2019 | 2 |
| Qwen | no | 0.484 | 0.4696 | 0.4474 | 0.1754 | 11 |
| Qwen | yes | 0.4131 | 0.3452 | 0.4079 | 0.1648 | 3.75 |


## Decision

Keep the public comparison experimental. With the gate on, Qwen patch
evidence improves #501 positive grid IoU from .3195 to .4246. Replacing
patches drops it to .3524, removing the cue to zero and reversing the cue
to .0078. At fixed cue, real Qwen features beat substituted features on
nine of eleven transfer photos after averaging the eight configurations.
The gate still gives thirty false selections per 64 background rows.
DINO helps more here, with .4972 and 28 false selections. Encoder,
feature resolution, block positions and precision differ, so the result
does not isolate an architectural cause.

The ungated static Qwen arm beats the earlier fixed four-cell disk's
.4380 IoU overall, but its .4474 small-object IoU trails the disk's
.5016. Both always produce an outline on the static background prompts.
Recalibrate presence separately. Test Qwen's unpooled 28² patch features
before adding a second encoder. Preserve the independent held panel for
a saved paired model comparison. For long recall, evict the exact same
earlier pixels on both arms and compare retained state against absent,
opposite-order and sham state. Record actual remaining context.

[Public tower and mask run](https://github.com/lotuseater/Lab_Train/actions/runs/53144215560)
and [processor FIFO run](https://github.com/lotuseater/Lab_Train/actions/runs/53144983163).
