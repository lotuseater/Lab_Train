# Matched spatial grids for static photo selection

The [previous comparison](PATCH-MEMORY.md) used 32×32 DINOv2 and
14×14 Qwen features. This control fixes the number of spatial samples,
then changes only pooling within each pre-merger tower arm.

## Reproduction

Use the same Python environment and public source files as the previous
comparison. From this directory run

```sh
python3 photo-history.py /tmp/ordered-grid --gap 0
python3 patch-memory-ablation.py /tmp/ordered-grid qwen-grid
python3 patch-memory-ablation.py /tmp/ordered-grid dino-grid
```

- Both backbones are frozen. The public Qwen3.5-2B vision tower sees
  448×448 images at patch size 16 and DINOv2-small sees 392×392 images
  at patch size 14. Both produce 28×28 patches. Model weights, widths,
  input sizes and training histories differ. The Qwen arm casts the loaded
  BF16 checkpoint to FP32 before vision inference. Both use FP32 operations.
- Use outputs after blocks 8, 16, 24 for Qwen and 4, 8, 12 for DINOv2.
  For each, compare individual vectors with 2×2 means of the same vectors
  before L2 normalization. Verify all 784 Qwen positions with a distinct-tile
  processor input and compare pooled raster rows to native grouped means.
  The Qwen merged control uses the same first two pooled layers but replaces
  the last pooled layer with the checkpoint's language-facing merger output.
- As fixed in [the original CPU trial](https://github.com/lotuseater/Lab_Train/pull/508),
  use local colour, disable area weighting, and keep the two seeds, matched
  300 updates × 8 draws, marker extraction and losses from the earlier study.
  Reduce each tap to a cosine-similarity map using the same recovered point.
  All three maps are resized to 48×48 for the same mask decoder. Turning on
  the separate presence gate changes only the decision at inference.
- Training uses 25 photos. Ordered development uses eight additional
  photos from #492. Transfer uses the 11 #501 training photos without
  fitting to them. Mean IoU is averaged over positive rows within each
  photo, then photos. Both-correct and false-selection counts include
  repeated translations. Static results use #493, scoring 28 instances
  on 14 photos at source resolution, including 21 small instances for
  boundary F1 at 3 pixels. All reported values average seeds 17 and 29.
  These are exposed development panels. No official held set or Combined
  checkpoint was used. The procedure explicitly routes the marked frame
  and measures mask quality, not question understanding.

A positive selection needs IoU ≥ 0.5 and higher overlap with the intended
mask than with its opposite. A negative needs an empty mask. Both counts
pairs passing on both sides. False counts selections on negative examples.
The gate can sacrifice valid masks when rejecting false selections.
KLT and region growth are disabled throughout.

The [DINOv2 job](https://github.com/lotuseater/Lab_Train/actions/runs/53145903942/job/164573901649)
completed. The original Qwen BF16 job reached the CPU limit without scores.
The [Qwen FP32 retry](https://github.com/lotuseater/Lab_Train/actions/runs/53148174970/job/164581083321)
uses the same code except for the two Qwen-only dtype changes. The original
non-grid modes keep their previous precision.

## Results

Ordered development and transfer results. Other replaces only the patch features with those of a different photograph. Swap reverses the indicated position by reversing the two marked frames.

| Tower | Grid | Gate | Dev IoU | Transfer IoU | Other | Absent | Swap | Both /108 | False /64 |
|---|---|---|---|---|---|---|---|---|---|
| Qwen | fine28 | off | 0.4053 | 0.5114 | 0.4353 | 0.0435 | 0.0136 | 16 | 64 |
| Qwen | fine28 | on | 0.2999 | 0.454 | 0.4229 | 0.0435 | 0.0098 | 26 | 40 |
| Qwen | coarse14 | off | 0.4169 | 0.501 | 0.4704 | 0.0487 | 0.0175 | 14 | 64 |
| Qwen | coarse14 | on | 0.2643 | 0.4548 | 0.4493 | 0.0487 | 0.0116 | 22 | 40 |
| Qwen | merged14 | off | 0.4057 | 0.4937 | 0.4763 | 0 | 0.0137 | 16 | 64 |
| Qwen | merged14 | on | 0.2871 | 0.4689 | 0.4575 | 0 | 0.0092 | 28 | 40 |
| DINOv2 | fine28 | off | 0.4605 | 0.5438 | 0.4304 | 0 | 0.0146 | 18 | 64 |
| DINOv2 | fine28 | on | 0.3781 | 0.5034 | 0.388 | 0 | 0.0123 | 34 | 36 |
| DINOv2 | coarse14 | off | 0.4393 | 0.5023 | 0.4628 | 0 | 0.014 | 16 | 64 |
| DINOv2 | coarse14 | on | 0.3152 | 0.4457 | 0.4087 | 0 | 0.0083 | 30 | 36 |

Static transfer to small and neighboring objects.

| Tower | Grid | Gate | IoU | Small IoU | Small F1 | False /11 |
|---|---|---|---|---|---|---|
| Qwen | fine28 | off | 0.5005 | 0.4877 | 0.2282 | 11 |
| Qwen | fine28 | on | 0.4393 | 0.453 | 0.2167 | 5 |
| Qwen | coarse14 | off | 0.4962 | 0.4635 | 0.1863 | 11 |
| Qwen | coarse14 | on | 0.4345 | 0.4312 | 0.1784 | 3.5 |
| Qwen | merged14 | off | 0.4932 | 0.4635 | 0.189 | 11 |
| Qwen | merged14 | on | 0.433 | 0.4354 | 0.1844 | 3.5 |
| DINOv2 | fine28 | off | 0.4852 | 0.4519 | 0.2198 | 11 |
| DINOv2 | fine28 | on | 0.4189 | 0.4206 | 0.2084 | 2 |
| DINOv2 | coarse14 | off | 0.4966 | 0.4633 | 0.1861 | 11 |
| DINOv2 | coarse14 | on | 0.4044 | 0.3959 | 0.1651 | 0.5 |

## Paired transfer differences

Average seeds per photo and compute left minus right. Resample 11 photos with replacement 10,000 times. Bounds are sorted means at zero-based indices 250 and 9749, descriptive only for this small exposed panel. For reproduction sort photo IDs lexically, start each comparison with s = 17, update s = (1664525 s + 1013904223) mod 2^32 per draw and take floor(11 s / 2^32).

| Contrast | Gate | Delta IoU | Wins /11 | Lower | Upper |
|---|---|---|---|---|---|
| Qwen fine vs pooled | off | 0.0104 | 6 | -0.0068 | 0.0286 |
| Qwen fine vs pooled | on | -0.0007 | 5 | -0.0337 | 0.0268 |
| Qwen fine vs merger | off | 0.0176 | 8 | 0.0039 | 0.034 |
| Qwen fine vs merger | on | -0.0149 | 6 | -0.0623 | 0.0231 |
| DINOv2 fine vs pooled | off | 0.0415 | 10 | 0.0187 | 0.0683 |
| DINOv2 fine vs pooled | on | 0.0578 | 10 | 0.0224 | 0.1018 |
| DINOv2 vs Qwen fine | off | 0.0325 | 9 | 0.0057 | 0.0573 |
| DINOv2 vs Qwen fine | on | 0.0494 | 9 | 0.0069 | 0.1026 |

## Independent transfer to the 125 additional #513 training photos

Append `--diverse` to each of the two grid commands. This selects only
the #513 gap-zero train panel for transfer, including 125 reviewed
foreground and 125 background points. Each pair has one of each.
The [CPU extension](https://github.com/lotuseater/Lab_Train/actions/runs/53148425065)
preserves the original training draw schedule, settings and #492/#493
panels. We checked equality of the development own and static metrics
between runs. No additional fitting on these 125 photos. Results are
exposed for development. The seven #501 held photos remain untouched.

## Results

Ordered development and transfer results. Other replaces only the patch features with those of a different photograph. Swap reverses the indicated position by reversing the two marked frames.

| Tower | Grid | Gate | Dev IoU | Transfer IoU | Other | Absent | Swap | Both /500 | False /500 |
|---|---|---|---|---|---|---|---|---|---|
| Qwen | fine28 | off | 0.4053 | 0.3426 | 0.3125 | 0.0148 | 0.0368 | 0 | 500 |
| Qwen | fine28 | on | 0.2999 | 0.3079 | 0.2796 | 0.0148 | 0.0262 | 34 | 316 |
| Qwen | coarse14 | off | 0.4169 | 0.3589 | 0.3428 | 0.0283 | 0.0467 | 0 | 500 |
| Qwen | coarse14 | on | 0.2643 | 0.321 | 0.3046 | 0.0283 | 0.0299 | 48 | 280 |
| Qwen | merged14 | off | 0.4057 | 0.3431 | 0.3363 | 0 | 0.0447 | 0 | 500 |
| Qwen | merged14 | on | 0.2871 | 0.3113 | 0.3034 | 0 | 0.029 | 42 | 290 |
| DINOv2 | fine28 | off | 0.4605 | 0.4115 | 0.3322 | 0 | 0.041 | 0 | 496 |
| DINOv2 | fine28 | on | 0.3781 | 0.3614 | 0.2659 | 0 | 0.0232 | 104 | 238 |
| DINOv2 | coarse14 | off | 0.4393 | 0.3701 | 0.3413 | 0 | 0.0418 | 0 | 500 |
| DINOv2 | coarse14 | on | 0.3152 | 0.3271 | 0.2789 | 0 | 0.0219 | 64 | 230 |


## Paired transfer differences

Average seeds per photo and compute left minus right. Resample 125 photos with replacement 10,000 times. Bounds are sorted means at zero-based indices 250 and 9749, descriptive only for this additional exposed panel. For reproduction sort photo IDs lexically, start each comparison with s = 17, update s = (1664525 s + 1013904223) mod 2^32 per draw and take floor(125 s / 2^32).

| Contrast | Gate | Delta IoU | Wins /125 | Lower | Upper |
|---|---|---|---|---|---|
| Qwen fine vs pooled | off | -0.0164 | 36 | -0.0246 | -0.0081 |
| Qwen fine vs pooled | on | -0.0132 | 36 | -0.0223 | -0.0038 |
| Qwen fine vs merger | off | -0.0005 | 59 | -0.0084 | 0.0077 |
| Qwen fine vs merger | on | -0.0035 | 49 | -0.0123 | 0.0053 |
| DINOv2 fine vs pooled | off | 0.0414 | 89 | 0.0294 | 0.0535 |
| DINOv2 fine vs pooled | on | 0.0343 | 76 | 0.0212 | 0.0471 |
| DINOv2 vs Qwen fine | off | 0.0689 | 94 | 0.0496 | 0.0882 |
| DINOv2 vs Qwen fine | on | 0.0535 | 79 | 0.0314 | 0.0764 |

## Decision and cost

Keep the language-aligned Qwen tower. On #513 finer Qwen patches alone
did not beat the merger and lost to simple pooling. Keep fine features
as a boundary cue given the small static F1 result. DINOv2-small adds
useful spatial evidence at equal patch count. Test it first as a frozen
offline teacher for a small Qwen mask head. Measure background rejection
and selection jointly. Even the strongest gated arm selected background
238/500 times on average. All ungated arms had zero fully correct #513
pairs. Refit on new independent sources with explicit negative supervision
and reserve fresh independent data for evaluation.

Three FP32 taps cost 9,633,792 bytes per Qwen photo or 3,612,672 for
DINOv2-small at 28×28, four times the respective pooled grids. For 172
photos the measured feature loops took 445.11 and 40.10 seconds on
separate CPU runners. These exclude weight loading and decoder training,
include pooled variants and the Qwen merger, and cannot estimate incremental
GPU serving latency. No language, OCR, chart or video regression testing
was performed. These tests do not justify changing the default tower.

See [per-seed results](patch-grid-results.json) for feature times and
per-photo IoUs. Each array starts with a feature-loop receipt.
