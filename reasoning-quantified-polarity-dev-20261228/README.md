# Quantified polarity and evidence binding · 28 December 2026

An independent bilingual development panel following BOARD 7476. Each situation explicitly enumerates two sample series. Records support pass, failure or an unrecorded result. The task asks whether all members of series A passed or whether no member passed. An unrecorded result may go either way. It is not a negative observation.

The 72 worlds have six evidence configurations, two quantifier forms, two record bindings and both languages. That makes **3,456 prompts and 1,728 matched pairs**. Each pair switches the series to which the records belong while preserving the query, entity mentions, and the word and punctuation multisets. Every flip changes the verdict. All 1,728 pairs match raw Qwen prompt length. Maxima are 109 English and 141 Ukrainian tokens. Exact counts are 576 true, 1,728 false and 1,152 unknown. A predictor that sees only the quantifier, even with world and language identity, can score at most 1,728 rows and zero complete pairs. The specific “all → unknown, no → false” shortcut scores 1,440 rows and zero pairs.

A direct three-state evaluator and independent enumeration of all completions recover every verdict from exported text. The scorer reports normalized class correctness, literal equality, both variants correct, change in prediction and complete bilingual worlds. The contrast measures use of the selected series' evidence on short finite registries. It supplies neither a full proof-depth benchmark nor a model result.

Send only the prompt. Keep the keys and examples outside CE and final confirmation. The separate [#251 development panel](../reasoning-signed-rendering-dev-20261228/README.md) still covers deep signed rules and rendering changes.

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/quantified-polarity-dev
diff -qr data /tmp/quantified-polarity-dev
python3 -B audit.py --external "$INPUTS" --tokenizer "$TOKENIZER" | cmp - AUDIT.json
python3 -B score.py --key data/dev-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows contain `id` and `answer`. Use the pinned [#242 audit inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). The [audit](AUDIT.json) records prompt lengths and zero detected overlaps against 203,746 named prior rows. Arbitrary paraphrases remain outside that check. Original examples under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
