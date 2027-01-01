# Offline teacher test for the Qwen mask decoder

The Qwen encoder stays frozen throughout. First fit reference heads on
the same 25 #492 source photos and dose used in #519. Then fit three Qwen
students on #513 only, each with 300 updates of eight draws and the same
draws, initial weights, objective scaling and architecture. Each uses the
same annotated masks. The teacher arms add a binary cross-entropy term
with weight 0.35 on soft foreground mask probabilities, for positive
examples. The Qwen teacher controls for adding a soft target from the
original architecture. The DINOv2 teacher supplies only logits on #513
training views. It never encodes #521.

Use the same two seeds as #526. At inference every arm uses only frozen
pre-merge Qwen features. The gated arms reuse the five-member original
#519 Qwen logistic ensemble at its fixed zero threshold, independent of
the mask head. The raw arms expose mask quality before the gate. All held
predictions for both seeds are computed before reading the #521 key.
This reuses the known #521 coordinate-matched diagnostic and gives no
evidence about a new source population or Combined 9B generation.
#501 held remains unopened.

To reproduce, rebuild the #521 pixel fixtures as described in
[the transfer report](BACKGROUND-HELD.md), then run

```sh
python3 photo-history.py /tmp/photo-memory --gap 0
python3 mask-teacher.py /tmp/photo-memory /tmp/coord-frames
```

## Results

| Qwen mask head | Gate | Foreground accepted /520 | Correct masks /520 | False /520 | Both /520 | Foreground IoU |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original #492 head | off | 516 | 38 | 520 | 0 | 0.2334 |
| Original #492 head | on | 386 | 36 | 196 | 12 | 0.1957 |
| Gold only | off | 520 | 114 | 520 | 0 | 0.3841 |
| Gold only | on | 390 | 106 | 196 | 34 | 0.3095 |
| Qwen teacher | off | 520 | 116 | 520 | 0 | 0.3806 |
| Qwen teacher | on | 390 | 110 | 196 | 42 | 0.3079 |
| DINOv2 teacher | off | 520 | 114 | 520 | 0 | 0.3805 |
| DINOv2 teacher | on | 390 | 110 | 196 | 42 | 0.3078 |

Paired difference in percentage points, averaging two seeds within each of the 65 sources. The 95% intervals resample sources, using the procedure in [the transfer report](BACKGROUND-HELD.md).

| Arm vs equal-dose gold only | Gate | Outcome | Difference | Lower | Upper |
| --- | --- | --- | ---: | ---: | ---: |
| Qwen teacher | on | Correct mask | 0.77 | -1.92 | 3.85 |
| Qwen teacher | on | False selection | 0 | 0 | 0 |
| Qwen teacher | on | Both correct | 1.54 | 0 | 3.46 |
| Qwen teacher | off | Correct mask | 0.38 | -2.31 | 3.46 |
| DINOv2 teacher | on | Correct mask | 0.77 | -1.92 | 3.85 |
| DINOv2 teacher | on | False selection | 0 | 0 | 0 |
| DINOv2 teacher | on | Both correct | 1.54 | 0 | 3.46 |
| DINOv2 teacher | off | Correct mask | 0 | -3.08 | 3.08 |

### Family breakdown

Each source contributes eight pairs per seed. The building slice contains only four sources.

| Arm | Family | Sources | Both correct | False | Foreground accepted | Correct masks | Mean IoU |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| gold | animals | 41 | 26 | 116 | 248 | 84 | 0.3462 |
| gold | buildings | 4 | 0 | 24 | 24 | 2 | 0.2258 |
| gold | made objects | 20 | 8 | 56 | 118 | 20 | 0.2511 |
| dino_teacher | animals | 41 | 32 | 116 | 248 | 86 | 0.3458 |
| dino_teacher | buildings | 4 | 0 | 24 | 24 | 2 | 0.2278 |
| dino_teacher | made objects | 20 | 10 | 56 | 118 | 22 | 0.2458 |
| qwen_teacher | animals | 41 | 32 | 116 | 248 | 86 | 0.346 |
| qwen_teacher | buildings | 4 | 0 | 24 | 24 | 2 | 0.2253 |
| qwen_teacher | made objects | 20 | 10 | 56 | 118 | 22 | 0.2464 |

[CPU workflow](https://github.com/lotuseater/Lab_Train/actions/runs/53158165144) and [per-source JSON](mask-teacher-results.json).

## Decision

The original #492 mask head and fixed gate reproduce #526 per source
and seed. More supervision on #513 increases correct gated masks from
36 to 106 out of 520, with the same 196 false selections. Dataset size
and source composition both change in that comparison. At matched #513
dose, the two teachers tie on the main gated counts. Neither improves mean
foreground IoU over gold alone. The soft-target experiment provides
insufficient reason to add DINOv2 to training or serving.

Use the #513 supervised mask head as a candidate for the next independent
evaluation. Prioritize better localization and background controls. Add
photo diversity among close background and small objects, and measure
boundary refinement on actual predicted masks before enabling it.
