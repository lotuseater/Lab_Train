# Worked second draws from a library trolley

An optional bilingual training add-on with **576 worked examples from 144
worlds**. Each world crosses returning or setting aside the first book
and English or Ukrainian. Two independently written ways of describing
the trolley and two directions of conditioning are balanced across groups.
Each question states its sampling procedure in ordinary language.

The four cells distinguish illustrations and hardcover binding. The
question conditions on one feature of the first book and asks for the
other feature of the second. Responses give a reduced fraction, explain
the eligible first and second selections, and state the exact favorable
and total ordered-pair counts. The generator independently reparses and
enumerates all ordered book pairs to verify the closed-form counts.

The [#293 held test](../reasoning-second-draw-20261228/README.md) uses
tickets, two named procedures and different phrases and totals. Each
training cell has 16–30 books, while every #293 cell has 2–14 tickets.
No #293 prompts or rows are used for this training release. Use the
existing #293 protocol and bytes if assessing transfer. The larger
training counts also mean the transfer check combines a setting,
wording and numerical-range change.

Add the training file only in an explicitly identified replay arm.
Retain a matched arm without this add-on. One world is one sampling
group and a contrast shares that group. The release is a narrow worked
candidate and provides no evidence of training benefit or a recommended
dose. No active replay mix or registered holdout has been changed.

The CPU Stage C reader retained every prompt and response at 512,
with maximum combined lengths of 171 English and 308 Ukrainian tokens.
The export contains 53,986 supervised tokens. The pilot overlap screen
found zero collisions against 70,983 named protected rows. It is a
lexical and ID check, with no general paraphrase guarantee.

## Reproduce

```sh
python -B reasoning-second-draw-worked-20261228/build.py
python -B -m unittest discover -s reasoning-second-draw-worked-20261228
python -B reasoning-second-draw-worked-20261228/qualify.py \
  --external "$INPUTS" --tokenizer "$TOKENIZER" --lab "$LAB" --json-include "$JSON_INCLUDE"
```

Use the pinned [#242 audit inputs and CPU reader](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md).
See the [training manifest](data/MANIFEST.json) and [qualification](QUALIFICATION.json).
