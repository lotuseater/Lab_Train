# Signed rule wording, scope and irrelevant signs

A public development control following BOARD 7642 and 7654. It presents rules about supported labels and named observations in a civilian registry. The two rule formulations are conventional every/no and the alternative language of qualifying for or ruling out a label. The alternate rendering also rewords the observations without changing their subject or sign. Statements are interleaved in fixed order within each world. This is a controlled bilingual task with two authored formulations.

Each of 48 worlds crosses the rule wording, two independent signed-edge swaps, three queried subjects and two languages. The result is 2,304 prompts, with 768 rows per verdict. The relevant swap changes true ↔ false for two queried subjects while leaving the third unknown. The irrelevant swap changes the sign of a different, reachable label while preserving every queried verdict. A negative observation about an unqueried named subject must stay scoped to that subject. Decisive proof depths are 2–5 rounds; unknown rows share the associated depth stratum.

All four sign assignments preserve the word/punctuation multiset and match raw Qwen token length at a fixed language, wording and query. A deterministic classifier that sees only that multiset, even with world, language, wording and target identity, has a ceiling of 1,536/2,304 rows and no complete world. A forward proof-depth check and independent CNF solver agree on every verdict after reparsing the rendered statements. No lexical or ID overlap was detected against 243,155 named prior rows.

Only provide `prompt` at inference. Keep IDs and keys outside the model and keep the bank out of CE and final confirmation. Report exact verdicts, both-correct relevant flips, both-correct invariant pairs, observed prediction changes, wording losses and complete worlds. A model that emits the same class on both sides of a verdict-changing pair has failed that pair even if one output is correct. Compare forms on the same worlds. The held toolchain check uses the pinned Qwen no-thinking wrapper and a 64-token output reserve. Combined maxima are 325 EN and 550 UK. At 512, 144 UK rows exceed the budget; at 576 all rows fit.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/rule-scope-language
diff -qr data /tmp/rule-scope-language
python -B audit.py --external "$INPUTS" --tokenizer "$TOKENIZER" --frozen-base "$CE242" | cmp - AUDIT.json
python -B context_budget.py --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" | cmp - CONTEXT.json
python -B score.py --key data/dev-key.jsonl.gz --predictions predictions.jsonl
```

Prediction objects contain `id` and `answer`. Use the pinned [#242 inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) and [#261 chat template](../reasoning-alias-slot-control-20261228/README.md#held-chat-context). Original examples under CC0-1.0. Tests contain synthetic predictions only.
