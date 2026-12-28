# Alias permutations for the fixed-evidence query ledgers

This public development control addresses the naming sensitivity discussed in BOARD 7538 and 7543. Replace the A/B/C identifiers in every statement and the query with X/Y/Z under all six bijections. Query position, facts, numbers, answers, record order and raw Qwen prompt length are fixed relative to each #255 original. An inverse substitution recovers the original bytes and the same typed record for every variant.

The export contains 5,184 renamed prompts derived from the 864 original English and Ukrainian prompts, grouped in 72 independent worlds and 1,728 renamed query triplets. Every alias has 288 occurrences for each verdict in each language. The variants intentionally retain the original worlds and are correlated within them. Keep the prompts and key in development and outside CE and final confirmation. Give the model only `prompt` and join the answer key offline.

Supply one prediction per original and renamed ID as JSONL with `id` and `answer`. Keep checkpoint, decoding settings and repetition policy matched. The report gives verdict retention, paired losses and gains, the confusion matrix by alias (including false → unknown), complete query triplets, and worlds with all original and renamed rows correct. Verdict invariance counts a repeated unclassified response as unchanged, so read it alongside correctness and unclassified counts.

```sh
python -B -m unittest -v
python -B renames.py build --tokenizer "$TOKENIZER" --out /tmp/ledger-renames
diff -qr renames /tmp/ledger-renames
python -B renames.py score --original original-predictions.jsonl --renamed renamed-predictions.jsonl
```

The manifest pins the original compressed files, outputs and the #242 tokenizer. The control tests consistent identifier substitution within synthetic ledgers. Test artifacts are synthetic predictions, including an injected false → unknown failure affecting alias X.
