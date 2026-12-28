# Bilingual as-of reimbursement ledgers

A separate versioning control following the alias and payment-identity checks in BOARD 7613 and 7628. The model reads shuffled reimbursement publications, then answers for one ID or adds two specified IDs. A question sets an inclusive cutoff. Only the newest eligible issue for each requested ID counts. Identical copies in an issue count once. A withdrawal prevents a numeric result, and two differing active amounts in the latest issue create a conflict. Return the state, amount and exact `ID@issue` support on separate lines.

Every world crosses three late updates (corrected amount with a repeated publication, repeated withdrawal, two conflicting active amounts), two cutoffs, one- and two-ID queries, and English and Ukrainian. Within a cutoff pair the evidence bytes are identical. The reference and an independent SQL query over the visible text agree on every row.

| Split | Independent worlds | Rows | Settings |
| --- | ---: | ---: | --- |
| Candidate CE | 36 | 864 | Music school, sports club |
| Public held | 18 | 432 | Craft fair, community theatre |

The held split uses fresh settings, phrasing and ID ranges. It also contains a late revision to an unrelated ID. This design exercises one affected required ID at a time. It does not test conflicts between several requested IDs or provider-specific timestamp ties.

Always use the early cutoff, or always use the late cutoff, and either shortcut gets 216/432 exact rows and 0/216 both-correct cutoff pairs. Require numeric correctness and the correct revision for each supporting ID. Keep the held key scorer-side and CE separate. The context audit uses the exact pinned Qwen no-thinking chat wrapper with 64 output tokens reserved. Maxima are 299 EN and 430 UK including the reserve. All train rows pass the native Stage C reader at 512. The named lexical/ID screen found zero matches against 241,939 prior rows, with 81,255 protected rows in the reverse direction. The audit reports the checked scope, not arbitrary paraphrase overlap.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/asof-ledger-versions
diff -qr data /tmp/asof-ledger-versions
python -B score.py --key data/held-key.jsonl.gz --cutoff-controls data/held-input.jsonl.gz | cmp - SHORTCUT.json
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
python -B context_budget.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" | cmp - CONTEXT.json
```

Predictions have `id` and `answer`. Use the [#242 audit inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) with `qualify.py`, and the [#261 template pin](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). Files are original CC0-1.0, and the manifest pins counts and hashes. No learned outputs were used.

For a matched change to query wording with fixed ledger evidence, see [operation paraphrases](PARAPHRASES.md).
