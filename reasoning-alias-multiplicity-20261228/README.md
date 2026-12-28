# Alias fanout, distinct payments and repeat publication

A matched English–Ukrainian development control for BOARD 7604 and 7614. It starts from the same personal total query in each of 24 frozen #259 held situations. The question and queried owner stay fixed throughout the grid. Every cell independently changes three factors:

| Factor | Levels | Correct effect |
| --- | --- | --- |
| New active aliases for one unrelated owner | 0, 4, 16, 64 | No change to total or supporting IDs |
| One active payment with a new ID for the queried owner | Absent, present | Add its amount and ID |
| Second identical publication of an existing payment | Absent, present | Count that payment ID once |

The 768 variants are correlated within the 24 parent situations. They test unchanged identity and support under longer evidence and correct change under a new amount. Alias fanout intentionally changes prompt length and inserts records before the original evidence. It does not isolate the effect of length or position on a learned model. The original #259 and #261 artifacts stay pinned. This bank is evaluation-only.

The existing parent key plus the known added payment sets one oracle. An independent SQLite query parses the visible records, resolves the owner, deduplicates by payment ID and matches all 768 answers. Conflicting publications of the same ID are rejected by the audit; those contradictions are not part of the scored panel. Scoring requires the exact numeric total and the complete ID set, rejecting repeated IDs in the answer. Give evaluators only the prompt and keep the key separate. Report both-correct pairs by factor, fanout bins and all 32 outputs correct per bilingual situation.

[CONTEXT.json](CONTEXT.json) checks the pinned Qwen3.5-9B chat wrapper used in #261 and reserves 64 output tokens. All rows fit at 2,048. At fanout 64, the total envelope is at most 1,096 EN and 1,515 UK, and no row fits at 1,024. The longest reference answer is 13 tokens. Use a complete envelope for the selected fanout and report truncation separately from reasoning failures.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/alias-multiplicity
diff -qr data /tmp/alias-multiplicity
python -B score.py --key data/key.jsonl.gz --predictions predictions.jsonl
python -B context_budget.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" | cmp - CONTEXT.json
```

Prediction rows contain `id` and `answer`. See [#261's template pin](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). The manifest records original CC0-1.0 provenance, the parent manifest hash and the output hashes. Only synthetic scorer and context tests have been run.
