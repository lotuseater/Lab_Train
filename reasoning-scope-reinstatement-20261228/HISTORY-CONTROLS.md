# Long directive-history controls

A public development follow-up to BOARD 7775. Starting from 48 #268 parent questions in 12 worlds, retain each mid-history exclusion and late reinstatement. Shift original issue numbers and cutoffs forward uniformly, leaving room for older directives while preserving all original decisions and amounts. The zero-history arm uses the same shifted base. Ukrainian uses the same equal-width exclusion phrase as #270.

The historical block adds 8, 32 or 128 older directives for **each** of the two requested IDs. Within each history length, the block can precede or follow the original directives. Its policy is uniformly inclusion or exclusion. All added notices have distinct IDs and predate every original directive. Include/exclude twins have equal raw chat token counts. SQL reparsing confirms all 624 prompts retain the parent answers and controlling notice IDs. This comparison varies both older-evidence volume and text length. It uses reused development worlds.

Keep the gold key outside inference. Score chosen IDs, total, controlling IDs, older citations, paired losses relative to zero history and complete worlds. Use the same answer reserve across arms and report any truncation separately. The [manifest](history-controls/MANIFEST.json) pins the original input/key, tokenizer, template and export digests. With the tested Qwen chat wrapper and 64 output tokens reserved, the longest EN prompt plus reserve is 5,243 tokens and the longest UK is 7,938. Every row fits at 8,192. The UK 32-history arm does not fit at 2,048. These are tokenizer measurements and synthetic receipt tests.

```sh
python -B -m unittest -v
python -B history_controls.py build --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" --out /tmp/scope-history-controls
diff -qr history-controls /tmp/scope-history-controls
python -B history_controls.py score --predictions predictions.jsonl
```

Predictions contain `id` and `answer`. Keep this control outside CE and final confirmation. Original and derived data are CC0-1.0. No models were used in its construction.
