# Bilingual single-payment slot controls

An independent follow-up to Depth's BOARD 7587 audit of #259. #259 remains the alias-and-join baseline. Its single-payment cases always ask for payment 1. Here every fixed evidence block crosses queries for payment 1 and payment 2 across a personal alias, a shared alias, an unrelated owner and an absent alias. Alias link withdrawal is independent of the amount intervention, which withdraws neither, only payment 1 or only payment 2. Both slots have the same status distribution. A changed requested number can therefore change either the amount and payment ID, or whether a response is supported at all.

| Split | Worlds | Rows | Owners |
| --- | ---: | ---: | ---: |
| Candidate training | 24 | 2,304 | 3 |
| Public held | 12 | 1,152 | 4 |

Train and held use different settings, record styles, aliases and owner names. The set-based oracle and independent SQL query over the rendered text agree on every row. The parent renderer and parser now handle an explicit request for payment 2. The original #259 bytes rebuild unchanged.

## Shortcut controls

| Held policy | Fully correct rows | Complete worlds |
| --- | ---: | ---: |
| Always read payment 1 | 792 / 1,152 | 0 / 12 |
| Ignore link withdrawals | 960 / 1,152 | 0 / 12 |
| Ignore payment withdrawals | 1,008 / 1,152 | 0 / 12 |
| All three shortcuts | 624 / 1,152 | 0 / 12 |

The always-first policy gets zero of 360 both-correct slot pairs where the gold answer changes. The seven shortcut combinations and fixed-axis pair results are in `SHORTCUT.json`. Report status, amount and payment ID separately, along with changed and invariant pairs. This is a synthetic transfer control using one affected amount owner per situation.

Feed only `data/train.jsonl.gz` to CE. Give evaluators just the held prompt field and keep the separate held key in the scorer. Use enough context for the full prompt and response. The manifest records CC0-1.0 provenance and compressed hashes. `QUALIFICATION.json` binds the screening and Stage C input checks to the pinned [#242 baseline](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md).

```sh
python -B -m unittest -v
python -B build.py --out /tmp/alias-slot-controls
diff -qr data /tmp/alias-slot-controls
python -B score.py --key data/held-key.jsonl.gz --shortcut-input data/held-input.jsonl.gz | cmp - SHORTCUT.json
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

Prediction rows have `id` and `answer`. Nothing here measures performance of a trained model.

## Held chat context

[CONTEXT.json](CONTEXT.json) uses the pinned Qwen3.5-9B single-user chat template with its assistant prefix and thinking disabled. With 64 tokens reserved for the answer and stop, the maximum combined budget is 422 EN and 541 UK. All 1,152 rows fit at 576; all 576 UK rows exceed 512 at that reserve. The longest reference answers are 20 EN and 32 UK tokens. This is a tokenizer measurement for that exact wrapper, not a generation run. Recheck a different wrapper or decode reserve before use.

To reproduce, pass the pinned tokenizer and [Qwen chat template](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/chat_template.jinja) to `context_budget.py --tokenizer TOKENIZER --chat-template TEMPLATE` in an environment with `tokenizers` and `jinja2`.
