# Point-authoritative outlines on real photos

This separate arm follows [BOARD 13501](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv). It uses same-photo instance changes to test whether a supplied point controls the answer. Within each English or Ukrainian group, the image bytes, prompt, and frame dimensions are identical. Moving the structured point selects a different foreground instance or a reviewed background surface. The prompt contains no object names, attributes, or coordinates. Existing named-object and advisory-point tasks stay available in [#461](https://github.com/lotuseater/Lab_Train/pull/461) and [#462](https://github.com/lotuseater/Lab_Train/pull/462).

| Split | Source photos | Distinct masks | Reviewed background points | Rows across EN/UK | Positive pairs per language |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 7 | 16 | 3 | 38 | 11 |
| Held | 5 | 11 | 5 | 32 | 7 |

The held photos contain three cat scenes and two cup scenes. Aggregate per photo as well as per language because translated prompts share pixels and labels. The held slice measures response to a point on those photos. Its size and categories limit generalization.

## Build and use

Use Python 3 and Pillow 13.0.0. From the repository root, run:

```sh
python3 candidates/real-photo-point-authority-v1/pack.py --out /tmp/photo-point-authority
python3 candidates/real-photo-point-authority-v1/verify.py /tmp/photo-point-authority
```

Each partition has an input file and a target file joined by ID. Pass the decoded image, prompt, and typed anchor to the model. Keep ID, filenames, hashes, and pairing keys out of the model context. The task uses integer x,y anchors from 0 to 1000 in the packaged photo frame, before model-specific resizing, cropping, or padding. Record the actual transform and check that each input point maps into the image consumed by the model.

For positive examples, the target has `status: outlined` and a complete 24×24 row-major mask using alternating background and foreground run lengths, starting with background. Background rows have only `status: target_absent`. Their listed surfaces were checked on the packaged photo, then checked for a 17×17 neighborhood free of labeled instance pixels. Backgrounds include bare floor, table, cloth, and backdrop surfaces. Source parents, licenses, exact hashes, and full-resolution mask references are in `sources.json`. Assets remain in the parent banks.

## CPU verification and model evaluation

The [CPU run](https://github.com/lotuseater/Lab_Train/actions/runs/53115269416) produced two byte-identical packs and checked the pairs, rows, and split boundaries. The gold 24×24 masks restored to the source frame reached mean IoU 0.7903 on train and 0.8821 on held, with minima 0.4060 and 0.7811. Restored masks included 15 of 16 train anchors and 11 of 11 held anchors. These numbers measure codec fidelity. Use the compact masks for codec agreement and the pinned full-resolution masks for boundary scoring.

For the Combined evaluation, report same-photo point-swap both-correct, donor-target wins, background abstention, and wrong-instance rates, with no-point and no-photo controls. Evaluate raw outlines before optional multi-seed refinement. Keep the KLT cue off. Measure answer-token exposure by task and language and match doses before attributing gains to point conditioning. This pack is ready for loader integration. The Native open-answer image reader and Combined 9B training and free decoding need their own verification.
