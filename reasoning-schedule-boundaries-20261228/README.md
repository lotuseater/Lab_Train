# Bilingual recurring schedules with reporting limits · 28 December 2026

Optional mathematical CE and a separate held panel for the 9B data candidate. Each problem joins two recurring schedules, keeps only events in a reporting window, and removes active breaks. The questions ask for a final count, a list of allowed minutes, and the list of coincident events before applying breaks.

| Split | English + Ukrainian rows | Independent worlds | Layout |
| --- | ---: | ---: | --- |
| Train | 1,536 | 192 | Elapsed minutes, one active break |
| Held | 768 | 96 | Clock times from 08:00, two active breaks, reversed record order |

Worlds cross two factors independently. Including the closing endpoint adds exactly one allowed event. Switching the active and archived labels on two break records changes the allowed events while keeping the schedules and every listed time fixed. The word, number and punctuation multisets also match. Every break includes its start and excludes its end. The fixed held break remains active in both swap variants. Some results are empty. Recurring intervals include hour-and-minute conversions, and held prompts require expressing clock times as elapsed minutes.

A set intersection of generated events and an independent minute-by-minute reader of the rendered text agree on every answer. On the 768 held rows, ignoring active breaks gets **0** allowed lists right, ignoring phase offsets gets **24**, and always including the closing endpoint or including the end of every break gets **384** each. Each consistently wrong endpoint rule misses every complete pair on its controlled factor. The 384 closing-endpoint pairs and 384 active-break pairs each change the reference answer. All 768 pair comparisons match raw prompt token length. Raw prompt maxima are 225 English and 364 Ukrainian tokens before the template and answer allowance. [Manifest](data/MANIFEST.json)

## Scores and data use

Feed only the prompt. Join the offline scorer by ID. It reports the count, the post-break list, the pre-break list and their joint correctness. Both rows must pass to count a pair, and all eight rows must pass to count one bilingual world. The free-text line lets reviewers inspect how a model explains its answer. The automatic score measures whether that line is present. It does not grade its semantics.

The pinned Stage C tokenizer and C++ layout check verify complete prompts and responses at 512 tokens. The training export contributes 111,744 supervised tokens per pass. The candidate was screened against named earlier held banks. The new held prompts were screened against named existing training, calibration and evaluation banks. The qualification detected zero collisions against 63,159 protected rows for new training and 216,643 named prior rows for new held. The receipt lists the sources. The checks cover IDs, text and distinctive phrase overlap. Arbitrary semantic equivalences remain unverified. The existing CE and held releases keep their pins. [Qualification](QUALIFICATION.json)

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/schedule-boundaries
diff -qr data /tmp/schedule-boundaries
python3 -B qualify.py --external "$INPUTS" --tokenizer "$TOKENIZER" \
  --base "$CE_242_TRAIN" --lab "$PINNED_LAB_CHECKOUT" --json-include "$JSON_INCLUDE" \
  | cmp - QUALIFICATION.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows contain `id` and the full `answer` string. Qualification uses the tokenizer, external inputs and C++ dependencies in [the #242 recipe](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). Keep held materials outside CE and checkpoint selection. The release is original [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). No training runs or generated model answers were used.
