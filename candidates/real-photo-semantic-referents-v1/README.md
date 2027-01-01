# Coordinate-free photo referring expressions

This sidecar adds descriptive English and Ukrainian prompts to the images and masks in [#452](https://github.com/lotuseater/Lab_Train/pull/452). The source photos, masks, licenses and train/held assignments are inherited unchanged. It contributes new referring expressions and controlled variants on those same scenes. Count each source photo once when reporting independent coverage.

| Split | Source photos | Reviewed positive targets | Positive rows | Absence rows | Ambiguity rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 75 | 66 on 61 photos | 132 | 54 | 14 |
| Held | 50 | 53 on 50 photos | 106 | 18 | 4 |

Positive expressions were authored while viewing the photo and the parent target reference. They identify visible attributes and relations, including color, position, distinctive objects and foreground/background. They contain no coordinates. The other rows inherit human-verified absent labels or multiple same-class objects from #452. Within each split, eight language-level cases use byte-identical descriptive text for a present target in one photo and an absent target in another. Tree negatives are still separate. Positive trees remain in [#450](https://github.com/lotuseater/Lab_Train/pull/450).

## Matched conditions

For no-anchor grounding, pass only the image and prompt from `input.jsonl`. Resolve its image path relative to the #452 data directory. Keep row IDs for joining results. The key, parent label rows and intervention metadata stay outside the model input. For held evaluation, keep the descriptive prompt and image unchanged when toggling any of the separately listed anchor conditions.

- `no_anchor` is the null side channel. Use for unassisted object selection or for testing geometry when no reference is carried through.
- `gold_point` is the fixed #452 reference point inside the original target. The point is supplied through the intended runner anchor input.
- `same_photo_wrong_point` is inside a different annotated instance in the same photo and outside the correct mask. Held contains ten such rows across two multi-cup scenes. The requested target and answer stay fixed.
- `misleading_point` on absence rows sits at an annotated object of another class. The correct response remains absence.
- Ambiguous rows have only the no-anchor arm. No instance is privileged as the gold answer.

For a two-stage runner, infer its own anchor from the image and coordinate-free prompt before edit generation. Preserve separate own-anchor, null, gold and wrong-point results. If the model has no structured anchor input, use a fixed hint wrapper for all supplied-anchor conditions and record that prompt change. `same-photo-pairs.jsonl` lists pairs with identical image bytes and different referring expressions and correct masks. Held has eight language-level comparisons spanning two independent photos. Evaluate independently by photo and report target selection, ambiguity and absence before polygon validity, mask IoU, boundary F1 or edit spill. Continue to run the broader no-point category and tree controls in #450 and report them separately.

Do not send this held set through supervised training. Train labels can be read from the train key and its pinned parent masks. This sidecar adds no images and does not establish an independent test beyond #452 if a model was already evaluated on it. The descriptions received a visual review. No model or scorer results were used to pick their wording.

## Rebuild and audit

From this directory use Python 3.12 and Pillow 13.0.0. The parent manifest SHA, annotation SHA and all generated JSONL digests are in `data/MANIFEST.json`.

```sh
python -B pack.py ../real-photo-referents-v2/data referents.tsv NEW_DATA
python -B verify.py ../real-photo-referents-v2/data data referents.tsv
```

The verifier checks parent photo and mask bytes, split assignments, source labels, exact-text photo swaps and safe placement of gold and donor points. No model is loaded by these commands.
