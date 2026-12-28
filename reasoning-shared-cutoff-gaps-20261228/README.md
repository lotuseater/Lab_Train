# Shared as-of cutoffs between ledger publications

This separate bilingual candidate addresses BOARD 7670, 7671 and 7676. Two named expense records evolve at different times. Three cutoffs are strictly between publication timestamps. One cutoff applies to every included ID. The prompt either includes both named IDs or explicitly excludes one. One ID can have no eligible history at the selected cutoff. Later publications can correct an amount, withdraw it or conflict with another amount in the same issue.

The output has four lines: states in query order, corresponding operand amounts, the total, and exact revision IDs in that order. A vertical bar separates per-operand fields. Use a dash for an unavailable amount or revision and for a total with any unavailable required operand. Score status, operands, total and support independently and together.

| Split | Worlds | Rows | Settings |
| --- | ---: | ---: | --- |
| CE candidate | 24 | 2,592 | School play, neighbourhood centre |
| Public held | 12 | 1,296 | Dress rehearsal, seed fair |

Each world crosses update order, late event type, three cutoffs, three scopes and two languages. The held split has separate settings, representations and identifier prefixes, plus an unrelated publication after all cutoffs. Set-based and SQL algorithms agree after the visible input is reparsed. Cutoff changes leave the evidence bytes fixed. In this fixture only one ID has correction/withdrawal/conflict alternatives and the second tests independent revision timing or missing history.

| Held shortcut | Fully correct | Rows reporting future support | Complete worlds |
| --- | ---: | ---: | ---: |
| Require issue to equal cutoff | 72 / 1,296 | 0 | 0 / 12 |
| Use latest issue everywhere | 576 / 1,296 | 528 | 0 / 12 |
| Use cutoff for first operand and latest for second | 1,080 / 1,296 | 216 | 0 / 12 |

Keep the held key scorer-side. Use only `data/train.jsonl.gz` as a CE candidate. Report operand and total correctness, future-support rows, cutoff pairs, scope triplets and complete worlds. Qualification found no detected ID or lexical matches against 248,275 named prior rows; the reverse check covered 88,455 protected rows. Native Stage C retained all 2,592 train rows at 512. The pinned Qwen no-thinking template with 64 tokens reserved for output fits all held rows at 512; maxima are 323 EN and 457 UK including the reserve.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/shared-cutoff-ledgers
diff -qr data /tmp/shared-cutoff-ledgers
python -B score.py --key data/held-key.jsonl.gz --shortcut-input data/held-input.jsonl.gz | cmp - SHORTCUT.json
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
python -B context_budget.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" | cmp - CONTEXT.json
```

Prediction rows contain `id` and `answer`. Use the [#242 audit inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) with `qualify.py` and the [#261 template pin](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). The original records are CC0-1.0. The released evidence is synthetic and includes no model runs.
