# Fixed Qwen outlines for refinement tests

The exporter recreates the #530 supervised head for seeds 17 and 29
and applies the #526 Qwen background gate at its original zero logit
threshold. Its only evaluation input is the #521 gap-zero panel. The
export does not apply edge refinement. It independently reruns the
#530 per-source score after writing the predictions and fails on drift.
#501 held is unopened.

Each JSONL record has the input row `id`, `seed`, `frame_sha256` of the
clean decoded RGB frame, and the zero-based `point_px` in x,y order in
the 448×448 source frame. The cue point comes from changed pixels in
the selected marked frame. An outlined result is row-major 48×48 RLE
alternating background and object, with zero allowed only for the first
run. An absent output uses `{"status":"target_absent"}`. The result
contains neither gold masks nor expected status. The downstream scorer
joins gold separately by ID and keeps each source's paired views,
languages and ordinals together.

The adaptive refiner can receive each existing outline and the clean
frame. Background decisions and masks that miss the marked point should
remain visible in the comparison. Report paired changes in IoU and
boundary F1 at three source pixels, point coverage, and false selections.
Use the same predictions across both scoring arms.

Regenerate the pixel fixtures as in [the held gate study](BACKGROUND-HELD.md),
then run the exporter with an unused output path:

```sh
python3 photo-history.py /tmp/photo-memory --gap 0
python3 export-predicted-outlines.py /tmp/photo-memory /tmp/coord-frames /tmp/qwen-masks.jsonl
```

CPU verified the 2,080 predictions and exact replay. The JSONL SHA-256 is
`e01ea258ce0c462673e829838516d7f6164a337a5571258f5c753651a9124da1`.
The [prediction artifact](https://github.com/lotuseater/Lab_Train/actions/runs/53163692728/artifacts/18411009764)
expires 2027-04-01. The exporter can reproduce it after that date.
