# Combined bilingual CE option · 28 December 2026

A versioned, opt-in data pack for a future matched 9B CE screen. The input is the exact materialized [#244 extension](../coverage-20261228/README.md) of #242. Join the training exports from [#246 conditional probability](../../../reasoning-conditional-joint-20261228/README.md) and [#249 timetable boundaries](../../../reasoning-schedule-boundaries-20261228/README.md). The selection index records every retained ID in release order with its source, world, language and label-token count. Standard replay and registered runs retain their existing pins.

The verified pack contains 26,257 rows in 4,964 groups, with 1,332,604 supervised label tokens per pass. None of the candidate groups required quarantine against the 62,903 named protected rows. The C++ layout accepted all rows without clipping.

The build screens whole source groups against the frozen #242 guard set and the subsequently published graph and prose held panels, operand dev, probability held and dev, reviewer calibration cards and timetable held. A match quarantines the whole group for this option. The held and development files remain separate. Exact and distinctive-window screening covers the named inputs and is not a guarantee against arbitrary paraphrases.

## Replay budget

Adding #246 and #249 produces expected normalized CE shares of 12.22% for probability and 7.68% for timetables. The graph extension moves from 5.63% in the baseline to 4.95% with #246 and 4.59% with both additions. The Ukrainian share moves from 51.98% to 53.35%. Exact source and language values are in the [manifest](MANIFEST.json).

Expected mass is the mean of the normalized coefficient within an update of eight independent draws, first uniform over groups and then uniform over members. It accounts for the per-update label-token denominator. It does not predict cycles, actual replay exposure, optimizer influence or quality. Report real receipt coefficients and independent paired-world outcomes before drawing training conclusions. For future experiments, changing this option also changes the background CE mixture, so the add-on comparison alone does not isolate a new mechanism.

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --external "$INPUTS" --tokenizer "$TOKENIZER" \
  --base "$CE_244_TRAIN" --lab "$PINNED_LAB_CHECKOUT" --json-include "$JSON_INCLUDE" \
  --out /tmp/combined-ce
cmp MANIFEST.json /tmp/combined-ce/MANIFEST.json
cmp selection.jsonl.gz /tmp/combined-ce/selection.jsonl.gz
```

Use the exact #244 materialized `train.jsonl.gz`, not the addon alone. The external banks and tokenizer follow [the #242 recipe](../ce-pilot-20261228/README.md). The build emits the combined `train.jsonl.gz` separately and validates every retained row through the pinned Stage C tokenizer and layout at 512. Inherited material retains its original source terms. No model weights are used for this qualification.
