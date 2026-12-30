# Counting by answer magnitude and statement length

Evaluation-only companion for BOARD 12388, 12390, 12399 and 12401. The legacy dev set had 81 of 85 count answers below 20. This panel crosses every exact answer **20–60** with statement counts **12, 18, 24, 25, 28 and 32**. Every world has two initial inventories, then 10–30 target-affecting updates. There is one dev world and three held worlds for every exact length/answer pair, giving **246 dev and 738 held worlds**, each in English and Ukrainian. The two views share one world ID and should be clustered together. The old below-20 panel remains the small-answer guard. Within the new panel, report 20–39 and 40–60 as separate slices.

The program samples conditional ledgers with nonnegative prefixes. Transfers, additions and losses are unconditional. Every update changes the queried inventory. Initial-count and first-eight-update shortcuts are excluded. Dev and held use different name pairs and surface wording; names, renderers and worlds differ jointly. Selection balances answer size and length without claiming that all graph widths or event mixtures are matched. Use statement count and updates as structural lengths. They do not imply a specific minimum number of model rounds.

## Native and free-answer use

`dev.jsonl.gz`, `held.jsonl.gz`, `dev_uk.jsonl.gz` and `held_uk.jsonl.gz` contain Native Stage A count records with exact formal source, answer, typed statements, ID and UTF-8 byte boundaries. Keep them separate. A read-only specialist comparison can materialize them in an isolated staging copy of the checkpoint's registered bank under new names such as `countmag_dev.jsonl.gz`, `countmag_held.jsonl.gz`, `countmag_dev_uk.jsonl.gz` and `countmag_held_uk.jsonl.gz`, then read them via Stage A `--extra` with the exact saved weights. This package provides no train split and changes no active catalog or G3 bank. Both languages have identical formal inputs per world, so use one formal view when reporting Stage A accuracy. The bilingual strings matter for a separate language/glue read.

For free generation pass only `prompt` from the corresponding `*-input.jsonl.gz`. Join by `id` and keep formal rows scorer-side. Compare complete answers, head and register readouts separately, with per-length and per-magnitude denominators and world-level resampling if needed. Keep held rows out of tuning. Under the pinned local Qwen9B no-thinking template, all prompts fit 1,024 with 32 output tokens reserved. The longest prompt is 539 tokens. Device and glue-reader qualification are separate.

## Verification

`verify.py` independently parses the visible English and Ukrainian statements and questions. It checks typed fields, byte endpoints, every intermediate balance, the signed total, and exact balance by length and gold number. Stage A's extracted Native reader accepted all 1,968 formal rows, and the native formal engine and grounding check agreed on all 984 English worlds (the Ukrainian rows have the same wire). Audited 83,833 pinned rows, including the current formal refresh and existing long-count banks. No exact world ID, normalized prompt, formal string or comparable role-normalized ledger overlapped. The audited scope is recorded in `OVERLAP.json`; it does not assert arbitrary paraphrase independence.

```sh
python -B build.py --out /tmp/count-magnitude-rebuild
diff -qr data /tmp/count-magnitude-rebuild
python -B verify.py | cmp - AUDIT.json
python -B overlap.py LAB_TRAIN_CHECKOUT PINNED_SOURCE_REVISION | cmp - OVERLAP.json
```

Original synthetic civilian data, CC0-1.0. No model was run on this panel.
