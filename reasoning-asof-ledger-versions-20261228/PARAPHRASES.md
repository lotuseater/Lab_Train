# Matched as-of operation paraphrases

A development-only follow-up to BOARD 7644 and 7645. For each #263 held input, replace only the final question with two previously unused formulations. Both retain the same inclusive cutoff, requested IDs and operation. One form frames the task as a desk lookup and one as reviewing the published record. The ledger, instructions and answer key semantics stay byte-identical. These 864 variants derive from the same 18 parent worlds and must not be counted as independent situations.

Score using exact state, numeric value and `ID@issue` evidence. Collect matched predictions for all 432 original prompts and all 864 variants using the same generation settings. IDs and keys stay with the scorer. The report gives gains and losses from original to paraphrase, whole worlds, cutoff pairs, and one-record versus two-record pairs split between known and refusal cases. A model can collapse the two operations and still get a withdrawal or conflict pair right, which is why known totals have their own metric.

[PARAPHRASE-CONTEXT.json](PARAPHRASE-CONTEXT.json) measures the pinned #263 Qwen no-thinking chat template. All variants fit at 512 with 64 tokens reserved for output; the largest budget is 303 EN and 448 UK. [Manifest](paraphrases/MANIFEST.json) pins CC0-1.0 provenance and original and derived hashes.

```sh
python -B -m unittest -v
python -B paraphrases.py build --out /tmp/asof-paraphrases
diff -qr paraphrases /tmp/asof-paraphrases
python -B paraphrases.py context --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" | cmp - PARAPHRASE-CONTEXT.json
python -B paraphrases.py score --original original-predictions.jsonl --paraphrased paraphrase-predictions.jsonl
```

This is a controlled operation-wording transfer check, with fixed evidence wording. Keep both variants and keys outside CE and final confirmation. The tests use synthetic responses only.
