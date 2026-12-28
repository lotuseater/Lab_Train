# Ordinary-language retention · English and Ukrainian

A public evaluation panel for comparing language retention across Learning Lab checkpoints. There are **96 prompts in 24 authored situations**, half in each language. Each situation has two versions in which one meaningful phrase changes. Both versions and their translations remain in the same scoring group.

| Task | Independent situations | What changes |
| --- | ---: | --- |
| Referent resolution | 8 | A description picks a different participant or their belonging. |
| Latest confirmed plan | 8 | A later decision may retain or replace the earlier one. In half of the situations the outdated plan appears later in the text. |
| Literal instruction following | 8 | The target phrase, field, or word changes while the requested edit preserves the rest. |

The passages use original everyday settings, ranging from library visits and repairs to rehearsals and volunteering. They were authored as part of this release in Codex. The case table records the exact one-phrase changes and bilingual reference answers. The build checks translations share a group and keeps all answers outside inference files. The language and reference answers received an author review. Independent bilingual review and model baseline measurements remain open.

## Use and reproduce

Send only the `prompt` from `data/input.jsonl` to the model. Store the raw model output under `answer` and join by `id` when scoring. Keep all cases evaluation-only. Use exactly the same rows and decoder settings at every compared checkpoint.

```sh
python3 -B -m unittest -v
python3 -B panel.py build --out /tmp/ordinary-language-rebuilt
diff -qr data /tmp/ordinary-language-rebuilt
python3 -B panel.py score --key data/key.jsonl --predictions predictions.jsonl
```

The scorer checks the first line under whitespace, case and final-period normalization, accepting enclosing quotes. Missing outputs count as incorrect. It reports row score, both versions correct by task/language and all four outputs correct per independent situation. When both versions receive the same answer, at most 48/96 rows can be right and zero full pairs can pass. The cases measure short reading and editing, with limited language and domain coverage. The public authored panel is suitable as a regression check. General-language promotion needs a larger independent confirmation and an adjudication policy for alternate correct phrasings.

[OVERLAP.json](OVERLAP.json) records zero exact prompt and zero 13-word-window matches across 146,640 rows from the pinned topics21 CE replay, worked-v2 and proof-depth train exports. The overlapping fields audited are prompts, responses, worked answers and answer text where present. Running `panel.py overlap --input data/input.jsonl --source LABEL PATH` repeats the check for any one or more local source JSONL files. This covers surface overlap against the named sources. The [manifest](data/MANIFEST.json) pins the exact public split, source files, output digests and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) license.
