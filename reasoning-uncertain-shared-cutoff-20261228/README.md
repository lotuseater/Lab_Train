# One uncertain cutoff for two ledger entries

A bilingual probability candidate following BOARD 7676 and 7688. Each ledger specifies a finite weighted draw of one historical cutoff. Both entries are read at that same cutoff. An active first entry may be revised or withdrawn before the second entry changes. The question asks for an exact reduced probability about paired values, a total, a missing total or a single entry.

For weighted cutoffs `t`, add the normalized weights of the snapshots that satisfy the requested event. The shortcut multiplies the separately marginalized values for each entry. It gives the correct reduced answer on 96/288 held rows and assigns positive probability to 96 impossible held events. The same comparison includes single-entry and unavailable-total controls. Record the number of impossible events receiving positive mass alongside exact fraction accuracy.

| Split | Worlds | Rows | Distinct cutoff choices |
| --- | ---: | ---: | ---: |
| Candidate train | 24 | 576 | 3 |
| Public held | 12 | 288 | 4 |

Held uses new civilian settings, identifier prefixes and ledger wording, two possible cutoffs in the middle interval, and an unrelated publication after the draw. Each split crosses corrections, withdrawals, languages and six event types. Direct snapshot enumeration and SQL reconstruction of each visible cutoff agree on all 864 answers. The worlds are synthetic and cover a finite set of exact, labeled ledgers.

Give the model only `prompt` and keep the held key with the scorer. The scorer reports numerical equality separately from the required reduced fraction, positive mass on impossible events, and all 24 rows correct per bilingual world. Feed only the opt-in train split to CE. The named overlap screen uses the published #242 checks. Native Stage C retains all 576 train rows at 512. The pinned Qwen chat wrapper with 64 output tokens reserved fits every held row at 512. Combined maxima are 304 EN and 393 UK.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/uncertain-shared-cutoff
diff -qr data /tmp/uncertain-shared-cutoff
python -B score.py --key data/held-key.jsonl.gz --independent-baseline | cmp - SHORTCUT.json
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
python -B context_budget.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" | cmp - CONTEXT.json
```

Prediction rows contain `id` and `answer`. Use the pinned [#242 audit inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) and [#261 chat template](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). The manifest records CC0-1.0 provenance and hashes. No learned-model outputs were used.
