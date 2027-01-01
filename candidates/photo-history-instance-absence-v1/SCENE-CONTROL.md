# Can the photo alone predict presence?

Run `python3 scene_control.py` from this directory with Pillow and the
sibling independent-photo-history-v2 assets. The predictor reads the
requested ordinal and compares the final 8×8 grayscale thumbnail with the
first two using summed absolute differences. It ignores intervening frames,
coordinates, object identity and masks. Labels are loaded after prediction.
The manifest and frame keys locate verified assets and never enter the distance.

[CPU run](https://github.com/lotuseater/Lab_Train/actions/runs/53147155471/job/164577889785)
on [the tested script](https://github.com/lotuseater/Lab_Train/pull/510).
Each of gaps 0, 8 and 64 gave the following **same** counts on train.

| Input | Presence correct | All four correct |
|---|---:|---:|
| Original |704/704|176/176|
| Markers withheld |704/704|176/176|
| Sham |704/704|176/176|
| Opposite donor against original labels |0/704|0/176|

Gaps reuse scenes. The three runs are repeated measures. This diagnostic
has direct access to both early frames even at gap 64. It demonstrates a
scene shortcut and says nothing about retention over a long context.
Use this set to exercise cross-photo rejection. Require same-scene changes
of the selected instance and exact mask scoring on independent photos
before crediting instance memory. A donor flip alone is insufficient.
