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

## Public 9B CPU smoke and boundary score

[GitHub Actions run 53111219340](https://github.com/lotuseater/Lab_Train/actions/runs/53111219340) ran the public Qwen3.5-9B GGUF at revision `3885219b6810b007914f3a7950a8d1b469d598a5`, Q4_K_M language weights and F16 vision projector, with the pinned llama.cpp b13880 CPU executable. Both weight-file digests, all predictions, and both score panels are in `qwen35-9b-q4-20270101-receipt.json`. These are the same six held examples as the earlier 2B smoke. Backend and precision also differ from the 2B run; this is a comparator, not a parameter-count ablation or a Combined-model result.

For the direct request no positive generated the polygon contract. All four positive responses contained point proposals (one nested), and those points hit the corresponding masks on a separate normalized-coordinate diagnostic. The direct prompt missed the missing-image status and gave plain text for target absence. The explicit box prompt produced four usable rectangles, correctly abstained for the pond and correctly flagged the missing image. Raw versus multi-seed IoU was .679→.673, pass at .5 was 4/4→3/4 and boundary F1 at 3px was .182→.249. Mean spill fell 13,470→12,562 background pixels. Refinement improved cabin IoU .712→.772 and reduced bird IoU .545→.463. Both-correct held photo swap was 1/1→0/1 and both-correct same-photo trunk swap was 1/1 in both arms. Keep the raw box as the default for this pilot and hold refined output for a test with better guards. KLT stays off.

The actual 2B boxes rescored with the same boundary metric are in `qwen35-2b-20270101-boundary.json` (mean F1 .204→.252). Next independent source data with cats and ambiguity are in Lab_Train #450. Use a verified observed anchor first, then compare same-photo own/swapped, blank or missing, and gold-point oracle with the same refiner. Keep the held image/key separation and cluster by source photo. The potentially reusable server client only makes a localhost inference request and checks the packaged photo hash; the one-off workflow is kept out of this merged data change.

## Native point-authoritative held scoring

Run after the saved Combined checkpoint produces a complete open-picture report:

```sh
python3 candidates/real-photo-outlines-20270101/compare-native-point-outlines.py \
  --native-result /path/to/stage-c-result.json --held /path/to/pack/held --out /path/to/paired-scores.json
```

The scorer joins the real PNGs and full-resolution masks from the [point-authoritative panel](../real-photo-point-authority-v1/). It checks the held input and target SHA-256 values and refuses missing or duplicated rows. Both outline arms use the same free-decoded 24×24 mask. The raw arm upsamples it to the source frame. The refinement arm additionally uses the existing multi-seed color growth and change budget in the same frame. It uses no KLT features or gold-mask inputs during refinement. No-photo and background outcomes are included separately. Both-correct requires distinct targets to pass within the same photo and language. A positive passes at IoU ≥ 0.5 and higher IoU against its own mask than against any other labeled instance.

[CPU fixture](https://github.com/lotuseater/Lab_Train/actions/runs/53116711003) used all 32 held rows and five real PNGs with the gold codec outputs as synthetic model responses. It rejected an incomplete receipt. Multi-seed applied to 16 rows. Mean IoU was .8821 raw and .8772 refined, boundary F1 at 3px .5640 and .6122, and mean spill 1,234 and 827 pixels. Both arms had 14/14 positive pairs and 10/10 background abstentions. These figures qualify the scorer and characterize the fixture. Model performance requires a saved Combined checkpoint and its actual free responses.

### Manifest-declared masks and EOS

The scorer accepts the original 24×24 pilot and a manifest-declared 24×24, 48×48, or 64×64 RLE bank. For the [#467 bank](../real-photo-point-authority-v2/), pass its checked-in `data/held` directory to `--held`. It verifies the manifest recorded by the Native run, the held JSONL hashes, and the image and mask hashes. A response that reached the token cap or stopped before EOS is counted as incomplete, even if the emitted text looks like complete JSON. KLT remains off.

[CPU fixture](https://github.com/lotuseater/Lab_Train/actions/runs/53118239981) verified every #467 manifest file and all 188 positive compact-mask anchor rows. The same synthetic gold-codec responses reproduced the original 24×24 numbers on 32 rows. On 70 held #467 rows across 14 photos, raw versus multi-seed was .9127→.8834 mean IoU, .8985→.7380 boundary F1 at 3px, and 520→633 mean spill pixels. Both arms retained 28/28 positive pairs and 14/14 background abstentions. All 102 syntactically complete token-cap controls across the two packs were counted as incomplete. These are codec/scorer measurements. Keep the raw output as the reference in the saved Combined-checkpoint comparison.

### Optional protected-pixel PNGs

Pass `--edits-dir /path/to/new-directory` with the Native scorer to save the raw and refined outlines as lossless PNGs in the packaged source frame. Valid EOS-terminated outlines receive an inward three-pixel magenta stroke. Abstentions, invalid replies, and incomplete generations produce no PNG. Each score receipt binds the edit to the source image hash and records its PNG hash, stroke area, and protected-pixel count. The renderer decodes the saved PNG and checks exact equality to the source RGB at every pixel outside the stroke.

The score also reports how often the supplied point lies inside the raw and refined masks, separately from boundary quality. The [CPU fixture](https://github.com/lotuseater/Lab_Train/actions/runs/53119128916) rendered 44 PNGs from the 24×24 panel and 112 from the 48×48 panel using synthetic gold-codec responses. Across repeated rows and both output arms, all 21,396,290 protected pixel positions matched. The same-photo donor swap on the 48×48 panel produced 56 wrong-instance selections, zero anchor hits, and zero both-correct pairs. This verifies the comparison and rendering path before a saved model supplies its own outlines.

### Matched-resolution refinement probe

The earlier 24×24 and 48×48 results used different photos. This [CPU probe](https://github.com/lotuseater/Lab_Train/actions/runs/53122233521) used the same 28 target instances from 14 independent held #467 photos at both resolutions and counted one language per target. It compared the raw gold codec mask, the existing multi-seed result, and a fixed image-only gate. The gate accepts a candidate only if it retains the supplied point and improves mean RGB contrast across its four-neighbor mask boundary by at least 10% and three RGB levels. It uses no KLT or gold mask during selection.

| Grid | Raw IoU | Existing refinement IoU | Contrast-gated IoU | Raw / existing / gated boundary F1 at 3px |
| --- | ---: | ---: | ---: | ---: |
| 24×24 | .8510 | .8458 | .8477 | .6237 / .6066 / .6220 |
| 48×48 | .9127 | .8834 | .8879 | .8985 / .7380 / .7719 |

The gate accepted 13 refinements at each resolution. At 24×24 it improved mean IoU on three photos and lowered it on five. At 48×48 it improved no photo and lowered mean IoU on seven. The 24×24 arms reduced off-target area from 906 pixels on average to 702 with existing refinement and 751 with the gate. At 48×48 raw spill was 520 pixels, compared with 633 and 678. Keep raw as the reference and the gate as research evidence. These fixtures do not establish how a saved model's own rough masks will respond.

### Paired photo outcomes and loss comparison (BOARD 13729)

Run `node test-photo-outcomes.mjs` here. The usual comparison also emits
`all.photoMacro` and per-language `photoMacro`. Average readings within a
target, targets within a photo, then photos equally. Pair deltas before
counting photo wins, ties (absolute difference ≤1e-12) and losses.
Small means strictly below 5% of the original annotation pixel area
relative to the full photo. Invalid or unfinished positives stay in the
denominator. For background anchors, report false outlines and explicit
correct absence separately. Zero selected pixels alone can reflect a
parse failure. These are background points on photos containing objects,
not a test on object-free photos. Keep the existing PNG verification.

Predeclare three arms from one saved parent with identical draws,
optimizer, image transform, completed labels including EOS, updates and
joint stream coefficients. For n_i supervised tokens in row i, use
sum(n_i^p * meanCE_i) / sum(n_i^p) across the **whole picture update**,
p = 1 (existing token mean), 0.5, 0 (equal rows). Use mixed-length
updates with multiple rows. Singleton updates make all three identical.
Log realized background and small-target weights. No class multiplier.
Select on separate development photos before testing on the locked panel.
Keep raw primary and KLT off. Report own vs none, donor/point controls,
both-correct, small-mask IoU and boundary F1, spill, false selections,
invalid/EOS counts, wall time, memory and EN/UK/math retention.
This defines an evaluation protocol only. It does not change Native loss.
