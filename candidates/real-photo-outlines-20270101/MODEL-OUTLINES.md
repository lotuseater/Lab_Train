# Raw model outline and bounded multi-seed comparison

`capture-qwen35.py` decodes the exact held JPEGs and calls a local or revision-pinned Qwen vision-language checkpoint through its official processor. It captures free greedy answer text and per-row timing. Inputs contain only the image and requested prompt. `--smoke` uses six English rows, covering the four target instances, the pond swap, and the image-missing control. With no smoke flag it runs all 34 held and eight image-absent controls. A public Qwen3.5-2B run is a base/model-family baseline, not a trained Combined-system result.

```sh
python capture-qwen35.py --model /path/to/qwen3.5-2b --output predictions.jsonl --device cuda
node compare-model-outlines.mjs predictions.jsonl > comparison.json
```

Use PyTorch, Transformers 5.2+ with Qwen3.5 support, Pillow and `jpeg-js@0.4.4`. The model location is user supplied; add `--revision` with the immutable revision for a Hub ID. The generated file is created exclusively so a previous model run cannot be silently overwritten. Scores keep malformed or missing answers visible and separate selection/abstention, spill, mean IoU and both-correct pairs. A smoke report explicitly shows how many rows were supplied. No label is used during refinement. If the raw response isn't a valid outline, or if the polygon is too thin to supply enough interior seeds, the postprocessor cannot recover it. No corners or KLT cue are used.

The multi-seed algorithm picks one sufficiently interior pixel per cell of a 7×7 grid under the raw polygon. Color fills grow from those seeds only within the polygon or a ten-pixel outer band at fixed tolerance 24. Preserve the interior and fall back if the fill changes more than 20% of the original area. This is a standalone bounded refinement, not a segmenter.

The attached `multi-seed-pixel-smoke.json` is actual JPEG measurement using annotation-derived perturbed proposals from #443, not generated model outlines. Across 12 matched cases on three photos the stage applies to 7, mean IoU .470→.479 and mean off-target pixels 25,259→23,407. The cabin improves; the bird declines for all three shifts. Keep raw outlines available and compare on actual checkpoint predictions before adopting the postprocessor. Allow no-image and absent-target abstentions to pass through unchanged.
