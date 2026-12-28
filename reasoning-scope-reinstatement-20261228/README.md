# Bilingual scope reinstatement after exclusion

An independent fixture following BOARD 7722 and 7724. Two named amounts are fixed. Originally both are included, then one is excluded. Finally, separate directives may restore the excluded ID, keep it excluded, or exclude the other ID. The effective directive is the latest one at or before the requested cutoff. Keep selected IDs, total and the two active directive IDs separate. Exact directive evidence includes exclusions.

| Split | Independent worlds | Rows | Settings |
| --- | ---: | ---: | --- |
| CE candidate | 24 | 576 | Rehearsal expenses, library reimbursements |
| Public held | 12 | 288 | Workshop refunds, garden club accounts |

Each world crosses four late assignments, three cutoffs and both languages. For a fixed assignment, the evidence text and order are identical across cutoffs. Held has novel names and wording and includes a third, unqueried account. A latest-directive map and SQL over the independently reparsed visible prompt agree on all 864 answers. A stale-veto control with oracle current directive IDs scores 240/288 overall, 0/48 reinstatement pairs and 48/48 other pairs. It still reports 288/288 correct directive IDs. The scorer separates amount, included record IDs, controlling directive IDs, both-correct pairs and complete bilingual worlds.

## Held span sidecar

`spans/held-spans.jsonl.gz` records disjoint half-open token ranges for whole directive statements. Roles are current, stale, future or unrelated to the queried IDs. The sidecar includes the rendered prompt SHA-256 and SHA-256 of input IDs serialized as a compact ASCII JSON integer array. It comes from the pinned Qwen single-user no-thinking chat template. Before reusing ranges, verify both hashes and the tokenizer/template pins. Keep the sidecar scorer-side. It provides locations for fixed-position masking experiments. No model, mask intervention or evaluation run has been performed.

With this template and a 64-token output reserve, maxima are 330 EN and 473 UK. All held queries fit 512, and native Stage C retains all 576 CE rows at 512. The named lexical/ID checks were clean in both split directions. Give evaluators just `prompt`, keep the key separate and use only the opt-in train split for CE.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/scope-reinstate-data
diff -qr data /tmp/scope-reinstate-data
python -B spans.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" --out /tmp/scope-reinstate-spans
diff -qr spans /tmp/scope-reinstate-spans
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows contain `id` and `answer`. Use the [#242 audit inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) with `qualify.py` and the [#261 template pin](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). The original data is CC0-1.0. The version history is synthetic and tests only one reinstatement per targeted account.

See the [matched stale-text and position controls](TEXT-CONTROLS.md) for full-text intervention comparisons.

See the [long-history controls](HISTORY-CONTROLS.md) for older directive counts and placement.
