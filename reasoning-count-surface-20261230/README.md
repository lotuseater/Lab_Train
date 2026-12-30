# Bilingual count input and answer surfaces

This held-only panel controls for the confusion between counting and number tokenization described in BOARD 11499, 11503 and 11511. Every target from 0 through 63 occurs in four worlds, one for each community setting. A world contains the same quantity in all 16 variants.

- **Copy or compute.** The copy task gives the final count directly. The compute task gives opening count, added count, and removed count. The final count is absent from its inputs. No intermediate balance is negative.
- **Digits or words in the record.** Operands and arithmetic are identical within the pair.
- **Digits or words in the answer.** Only the answer-format instruction changes.
- **English or Ukrainian.** Each world uses both languages. The four settings vary the surface framing, while the record grammar and two-change arithmetic are deliberately fixed.

The **4,096 rows in 256 worlds** isolate surface effects at short depth. They do not test long ledgers, open-ended prose, or untrained target magnitudes above 63. The separate [count question-switch](../reasoning-count-question-switch-20261230/README.md) panel covers long stories and choosing which register to read.

Send the `prompt` string alone from `held-input.jsonl.gz`. IDs are transport fields. Use `id` and `answer` for predictions. The scorer checks the full response, with surrounding whitespace ignored. For words it accepts case and apostrophe variants, and either spaces or hyphens between tens and units. Extra prose and missing answers are wrong. Scores distinguish numeric correctness from compliance with the requested format, report 0–9, 10–19 and 20–63 separately, and count all eight variants correct within each language/world. When estimating uncertainty, resample whole worlds.

The independent text parser decodes visible numbers and recomputes the arithmetic. It checks every answer and the pairing of operands across language and surface variants. The copy-opening shortcut scores 0/2,048 compute rows by construction. Ignoring tens yields 560/4,096 format-exact rows overall. The source-surface echo control uses the correct number but ignores the requested representation, so it is numerically correct on all rows and format-correct on only half.

The audited local Qwen3.5-9B no-thinking template uses at most 99 input tokens, with 32 answer tokens reserved. The token receipt measures the gold continuation on each wrapped prompt; the digit answers from 10 through 63 each take two gold tokens under this tokenizer. This is a tokenizer and data check, with no trained-model result. The exact normalized overlap audit covers only the six pinned sources named in `OVERLAP.json`.

```sh
python -B build.py --out /tmp/count-surface-rebuild
diff -qr data /tmp/count-surface-rebuild
python -B verify.py | jq 'map_values({all,copy,compute,joint_copy_compute_surfaces})' | cmp - SHORTCUTS.json
python -B verify.py --predictions predictions.jsonl
python -B context_budget.py TOKENIZER_JSON CHAT_TEMPLATE | cmp - CONTEXT.json
```

Original synthetic civilian data, CC0-1.0. The manifest records counts and digests. There is no CE split.
