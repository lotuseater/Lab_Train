# Background rejection on new photo sources

The mask decoder and tower stay fixed. The original gate and mask decoder
are fit on the same 25 #492 training photos and draw schedule as the
[matched-grid study](PATCH-GRID.md). For each #513 photo we predict with
a gate fit on the other four folds. All rows for a photo and creator stay
in the same fold. The sort key is SHA-256 of the photo ID with ID to break
ties, then round-robin assignment to five folds of 25 photos. The two
refit arms use identical steps, draws, objective and decision threshold.
The second arm adds local patch affinity and mask logit summaries.

```sh
python3 photo-history.py /tmp/photo-memory --gap 0
python3 background-gate-cv.py /tmp/photo-memory dino-grid
python3 background-gate-cv.py /tmp/photo-memory qwen-grid
python3 background-cue-control.py
```

The diagnostic uses exposed gap-zero training data with explicit marker
routing. There are 500 foreground/background pairs across 125 photo worlds.
Both requires the intended foreground mask to pass the existing overlap rule
and its reciprocal background row to return empty. AUC measures gate scores
before masking. Position-only receives the cue center. The colour control
adds local RGB evidence with no frozen tower or mask decoder. Counts average
seeds 17 and 29. These two seeds and repeated prompts do not multiply the
number of independent photos.

| Tower | Gate | AUC | False /500 | Both /500 | Foreground masks correct /500 | IoU |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwen | original | 0.7265 | 316 | 34 | 100 | 0.3079 |
| Qwen | refit | 0.9676 | 30 | 78 | 92 | 0.3043 |
| Qwen | refit_local | 0.9665 | 38 | 76 | 90 | 0.301 |
| DINOv2 | original | 0.7616 | 238 | 104 | 160 | 0.3614 |
| DINOv2 | refit | 0.9874 | 22 | 156 | 170 | 0.3843 |
| DINOv2 | refit_local | 0.9885 | 20 | 162 | 172 | 0.3886 |

| Evidence without an encoder | AUC | False /500 | Foreground accepted /500 |
| --- | ---: | ---: | ---: |
| position | 0.9316 | 30 | 406 |
| colour | 0.893 | 56 | 360 |
| position_colour | 0.918 | 46 | 396 |

A photo split alone leaves a strong coordinate shortcut. The marker center
ranks foreground versus background with AUC .932. Added local features have
to beat that baseline on new source-disjoint photos where marker positions
are matched across labels. Add nearby background points and examples of
off-center objects. Keep outlines in the evaluation so a model must both
reject background and return the intended instance when present.

[Encoder CPU jobs](https://github.com/lotuseater/Lab_Train/actions/runs/53151495008)
and [position/colour CPU job](https://github.com/lotuseater/Lab_Train/actions/runs/53151833340).
See [per-seed JSON](background-gate-results.json).
