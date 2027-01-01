# Raw model outline and bounded multi-seed comparison

`capture-qwen35.py` decodes the exact held JPEGs and calls a local or revision-pinned Qwen vision-language checkpoint through its official processor. It captures free greedy answer text and per-row timing. Inputs contain only the image and requested prompt. `--smoke` uses six English rows, covering the four target instances, the pond swap, and the image-missing control. With no smoke flag it runs all 34 held and eight image-absent controls. A public Qwen3.5-2B run is a base/model-family baseline, not a trained Combined-system result.

```sh
python capture-qwen35.py --model /path/to/qwen3.5-2b --output predictions.jsonl --device cuda
node compare-model-outlines.mjs predictions.jsonl > comparison.json
```

Use PyTorch, Transformers 5.2+ with Qwen3.5 support, Pillow and `jpeg-js@0.4.4`. The model location is user supplied; add `--revision` with the immutable revision for a Hub ID. The generated file is created exclusively so a previous model run cannot be silently overwritten. Scores keep malformed or missing answers visible and separate selection/abstention, spill, mean IoU and both-correct pairs. A smoke report explicitly shows how many rows were supplied. No label is used during refinement. If the raw response isn't a valid outline, or if the polygon is too thin to supply enough interior seeds, the postprocessor cannot recover it. No corners or KLT cue are used.

The multi-seed algorithm picks one sufficiently interior pixel per cell of a 7×7 grid under the raw polygon. Color fills grow from those seeds only within the polygon or a ten-pixel outer band at fixed tolerance 24. Preserve the interior and fall back if the fill changes more than 20% of the original area. This is a standalone bounded refinement, not a segmenter.

The attached `multi-seed-pixel-smoke.json` is actual JPEG measurement using annotation-derived perturbed proposals from #443, not generated model outlines. Across 12 matched cases on three photos the stage applies to 7, mean IoU .470→.479 and mean off-target pixels 25,259→23,407. The cabin improves; the bird declines for all three shifts. Keep raw outlines available and compare on actual checkpoint predictions before adopting the postprocessor. Allow no-image and absent-target abstentions to pass through unchanged.

## Actual 2B direct-outline smoke

GitHub Actions [run 53109453288](https://github.com/lotuseater/Lab_Train/actions/runs/53109453288) ran Qwen/Qwen3.5-2B at `15852e8c16360a2fea060d615a32b45270f8a8fc` on CPU. None of the four positives emitted the requested outline JSON; the bird and two trunks produced normalized `point_2d` replies, all inside the corresponding reference regions (left and right separated), and the cabin produced a normalized `bbox_2d`. The pond absence was correct in natural language, and the missing-image JSON was correct. No strict-polygon refinement was possible. In a separate diagnostic, converting the actual model cabin box with round(x × 447/1000) and refining it raised mask IoU .695→.760, with off-target pixels 31,955→22,406 and target recall 1.000→.994. That is one actual proposal, not evidence for all four contour tasks. Exact outputs and scores are in `qwen35-2b-20270101-direct-receipt.json`.

`--proposal-box --smoke` requests native `bbox_2d` explicitly. This separate model arm converts only a validated box into an initial rectangle, records `proposalBox:true`, and compares it with the same multi-seed algorithm. It never upgrades a point to a contour. Install the matching Torchvision build even when evaluating JPEGs only; the model's automatic processor construction loads a video-processor component.

## Actual 2B box-prompt comparison

[GitHub Actions run 53110038185](https://github.com/lotuseater/Lab_Train/actions/runs/53110038185) repeated the six cases at the same model revision using explicit native box prompts. All four positive rows supplied usable rectangles. Mean mask IoU was .655 raw and .672 after multi-seed. IoU≥.5 was 3/4 for both (the right trunk was .498). The change-budget guard accepted only the cabin, where IoU .695→.760 and off-target pixels 31,955→22,406. On the other three, the raw rectangles were preserved. The pond received a false-positive animal box. The absent-image answer remained correct. Thus the explicit box prompt improves actionability on these positive rows but harms the one absence control relative to the direct prompt's correct prose. Neither same-prompt/photo-swap nor the two-trunk both-correct pair passed at IoU .5. No KLT. See `qwen35-2b-20270101-box-receipt.json` for all predictions, row scores and source run.
