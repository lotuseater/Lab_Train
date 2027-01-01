# Does retaining the marked locations help an outline decoder?

This public CPU diagnostic uses a 6,689-parameter base CNN and a 7,386-parameter variant. The first two
images write two 48×48 uint8 maps of magenta contrast (4,608 bytes).
At read time the query's explicit first/second keyword selects a map.
Subtract the unmarked photo's map, then supply the difference and two
radial features around its centroid alongside RGB. Only the mask decoder
is learned. There is no target mask, point coordinate or annotated object
in the decoder input. The known marker colour and write positions, final
unmarked reference and fixed bilingual routing make this a favourable
test. It cannot establish learned event detection, free language reasoning,
or long-context recall.

Run with Python 3.12, Pillow 13.0.0 and torch 2.9.1+cpu, in this directory.

```sh
python3 photo-history.py /tmp/photo-memory --gap 0
python3 photo-memory-probe.py /tmp/photo-memory base
python3 photo-memory-probe.py /tmp/photo-memory aux
```

Use a new directory. These are the public training photos from
[#467](ATTRIBUTION.md) and [#493](../real-photo-small-adjacent-v1/ATTRIBUTION.md).
No held photos. No KLT or postprocessing. The script reads only the two marked
and final frames and rejects any gap other than zero.
The companion JSON preserves per-photo and per-row metrics from the run.

## Ordered selection

Use the same 25 training photos (376 rows), initial weights and 300 AdamW
updates of eight draws each for memory off and on, separately at each seed.
The base uses binary cross entropy with positive weight four and soft Dice.
After inspecting the base results, the exploratory variant adds local colour
differences and a separate foreground logit (positive weight 0.30, threshold
zero). On positives it divides the per-row mean BCE by the square root of
foreground fraction floored at 0.01 and adds soft Dice. Architecture, loss
and initialization differ between variants. Only the within-variant ON/OFF
comparisons match initialization exactly. Test on all cats
and farm animals, eight other photos (128 rows). Donors reverse the order
of the same two images while preserving the final frame and question.
Sham is an identical cloned state. The evaluation unit is a photo.
Grid IoU averages positive rows within each photo then photos equally.
Both-correct counts pairs where each positive has IoU ≥0.5 and beats its
paired alternative, and each background answer is empty. Pairs reuse
photos and include translations. These counts are descriptive.

### Base

| Seed | State | Grid IoU | Correct positives /96 | Both /64 | False selections /32 |
|---|---|---|---|---|---|
| 17 | off | 0.0321 | 0 | 0 | 16 |
| 17 | own | 0.4446 | 28 | 0 | 32 |
| 17 | absent | 0.0000 | 0 | 0 | 0 |
| 17 | swap | 0.0072 | 0 | 0 | 32 |
| 17 | sham | 0.4446 | 28 | 0 | 32 |
| 29 | off | 0.0601 | 4 | 0 | 8 |
| 29 | own | 0.4574 | 28 | 4 | 32 |
| 29 | absent | 0.0000 | 0 | 0 | 0 |
| 29 | swap | 0.0170 | 0 | 0 | 32 |
| 29 | sham | 0.4574 | 28 | 4 | 32 |

### Auxiliary variant

| Seed | State | Grid IoU | Correct positives /96 | Both /64 | False selections /32 |
|---|---|---|---|---|---|
| 17 | off | 0.0000 | 0 | 0 | 0 |
| 17 | own | 0.1942 | 8 | 0 | 8 |
| 17 | absent | 0.0000 | 0 | 0 | 0 |
| 17 | swap | 0.0003 | 0 | 0 | 16 |
| 17 | sham | 0.1942 | 8 | 0 | 8 |
| 29 | off | 0.0000 | 0 | 0 | 0 |
| 29 | own | 0.2018 | 4 | 0 | 8 |
| 29 | absent | 0.0000 | 0 | 0 | 0 |
| 29 | swap | 0.0023 | 0 | 0 | 16 |
| 29 | sham | 0.2018 | 4 | 0 | 8 |

## Static transfer to small and nearby objects

#493 provides 14 additional photographs with 28 foreground instances and 11 background points. Use one language per target. Render the input point once and read the first slot. The wrong-RGB arm replaces only the decoder RGB channels with a different photo, keeping the original marker and reference contrast fixed. Fixed disks use the same computed centroid at radii four and eight in grid units. Restore masks to the source resolution with nearest-exact sampling. Small means under 5% of the original area (21 instances). Boundary F1 uses four-neighbour inner edges and a three-pixel Euclidean tolerance. Results here are means over instances on the original human masks.

### Base

| Seed | Arm | IoU | Small IoU | Small boundary F1 | Mean spill px | False selections /11 |
|---|---|---|---|---|---|---|
| 17 | off | 0.0768 | 0.0580 | 0.0352 | 21761 | 7 |
| 17 | own | 0.3824 | 0.3198 | 0.0934 | 8093 | 11 |
| 17 | wrong_rgb | 0.3692 | 0.3251 | 0.0873 | 8120 | 11 |
| 17 | disk4 | 0.4380 | 0.5016 | 0.2108 | 431 | 11 |
| 17 | disk8 | 0.4204 | 0.3471 | 0.0695 | 6287 | 11 |
| 29 | off | 0.0755 | 0.0606 | 0.0334 | 24590 | 6 |
| 29 | own | 0.3005 | 0.2347 | 0.0441 | 14429 | 11 |
| 29 | wrong_rgb | 0.2859 | 0.2243 | 0.0286 | 14215 | 11 |
| 29 | disk4 | 0.4380 | 0.5016 | 0.2108 | 431 | 11 |
| 29 | disk8 | 0.4204 | 0.3471 | 0.0695 | 6287 | 11 |

### Auxiliary variant

| Seed | Arm | IoU | Small IoU | Small boundary F1 | Mean spill px | False selections /11 |
|---|---|---|---|---|---|---|
| 17 | off | 0.0000 | 0.0000 | 0.0000 | 0 | 0 |
| 17 | own | 0.4106 | 0.4303 | 0.2165 | 1769 | 2 |
| 17 | wrong_rgb | 0.2242 | 0.2447 | 0.0941 | 2304 | 6 |
| 17 | disk4 | 0.4380 | 0.5016 | 0.2108 | 431 | 11 |
| 17 | disk8 | 0.4204 | 0.3471 | 0.0695 | 6287 | 11 |
| 29 | off | 0.0231 | 0.0040 | 0.0012 | 7170 | 3 |
| 29 | own | 0.4243 | 0.4316 | 0.2119 | 2187 | 2 |
| 29 | wrong_rgb | 0.2546 | 0.2612 | 0.1001 | 3094 | 7 |
| 29 | disk4 | 0.4380 | 0.5016 | 0.2108 | 431 | 11 |
| 29 | disk8 | 0.4204 | 0.3471 | 0.0695 | 6287 | 11 |

## Decision

Keep both variants experimental. The base follows the remembered marker
(swapping the maps reverses the target), yet on the static panel replacing
RGB costs just 0.013–0.015 IoU. The fixed four-cell radius disk beats the
base on both seeds. The variant reduces static background selections from
11/11 to 2/11 and becomes sensitive to wrong RGB. Its ordered photo IoU
falls from 0.445–0.457 to 0.194–0.202. Neither variant beats the disk on
static mean IoU. This is evidence for keeping explicit point and absent
controls. It does not justify enabling either mask head by default.

Next separate the presence gate from local colour and area weighting.
Train on varied scales and nearby background points. Compare frozen
spatial tower features at fixed anchor and byte budget, then qualify
on new source families. Keep both exposed panels for development only.
Timings in the JSON are wall seconds for CPU training and single-batch
forward milliseconds per row, excluding preparation. No deployed latency,
GPU, visual encoder or Combined inference is measured.

- [Base run](https://github.com/lotuseater/Lab_Train/actions/runs/53142818422)
- [Auxiliary run](https://github.com/lotuseater/Lab_Train/actions/runs/53142974757)
- [Joint reproduction](https://github.com/lotuseater/Lab_Train/actions/runs/53143057231)

All 42 JSON records reproduced exactly after removing timings and the added variant label. Run results are in [photo-memory-results.json](photo-memory-results.json).
