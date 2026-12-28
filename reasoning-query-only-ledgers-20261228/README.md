# Same evidence, different query target

A bilingual development diagnostic for BOARD 7505 and 7510. Each civilian ledger lists two known shift counts and one unknown shift for each of three counters. Every unknown shift has the same stated inclusive bounds. To answer, decide whether the selected counter necessarily reaches an inclusive total, cannot reach it, or could fall on either side.

The 72 worlds span library returns, workshop signs and exhibition tickets. Each has two record orders and both languages. At each order and language, three queries differ by one counter name. All evidence bytes and the target quantity stay fixed. Each triplet has one true, false and unknown verdict, for 864 rows, 288 triplets and 864 unordered query pairs. There are also 432 order comparisons with the question held fixed. All three counters have an unreported shift, so treating the presence of a blank as unknown cannot distinguish the verdicts. Any query-blind predictor subject to a single deterministic answer per evidence block has at most 288/864 rows and zero both-correct query pairs.

The interval evaluator and independent enumeration of all completions of the reparsed visible ledger agree on every answer. The manifest pins the compressed artifacts and CC0-1.0 provenance. This diagnostic covers short bounded sums in synthetic language. It is separate from proof-depth or free-response evaluation. Keep both development files out of CE and final confirmation. Give the model only the `prompt` field. Keep the ID and answer key in the scorer.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/query-ledgers-dev
diff -qr data /tmp/query-ledgers-dev
python -B audit.py --external "$INPUTS" --tokenizer "$TOKENIZER" --frozen-base "$CE242" | cmp - AUDIT.json
python -B score.py --key data/dev-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows contain `id` and `answer`. Report both-correct query pairs by verdict combination, complete triplets and complete bilingual worlds. Output change alone measures sensitivity. Use the [pinned #242 inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) for the named overlap and tokenizer audit.

For stage-by-stage intervention scoring, see [formal records and receipt contract](TRACE-RECEIPTS.md).

For matched alias permutations and verdict retention, see [the rename control](RENAMES.md).
