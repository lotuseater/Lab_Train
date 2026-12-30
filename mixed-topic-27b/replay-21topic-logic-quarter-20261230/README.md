# Topics21 with a quarter of eligible replay replaced by bilingual logic

Data for BOARD 11315 and Combined V1 §8b. The original topics21 file contains 96,507 rows. With its five compare-fixture ID exclusions and pinned near-compare v2 sidecar, Stage C can draw 89,508 rows in 74,113 groups. The treatment replaces **22,377 eligible rows** and **18,528 eligible groups**. This is exactly one quarter by eligible rows and the nearest whole group to one quarter under grouped sampling. Total file rows, row positions, group membership, group count, English/Ukrainian counts, and exclusions match the control. Replaced groups are whole singleton or bilingual topics21 groups. Bilingual groups contain two renderings of the same source question. Keep the v2 sidecar and all usual compare exclusions.

The 11,616 distinct teacher prompts are the train-only projections of Lab_Train #360, #374, #375 and #377. Every source example is used at least once, and 22,377 slots require 1–3 uses per example. Replacement IDs include the original bank and question ID. Replacements carry only replay fields. The other source rows are byte copies in their original places. The manifest pins the four source revisions and their shard digests, the replay and near sidecar hashes, fixture hashes, draw denominators, and reuse counts. All four held families stay in their source banks. The audit finds zero normalized exact prompt matches against their 6,720 held rows and no teacher ID or world group shared with held. There is no claim about semantic overlap with external material.

## Stage C handoff

Register the folder `Lab_Train/mixed-topic-27b/replay-21topic-logic-quarter-20261230/data` and the exact pins in `data/MANIFEST.json`. Give it the topics21 reader's full-file, by-group, epoch behavior and the unchanged near sidecar. The pack is a matched comparison input for the owner of §8b.

The checked Qwen tokenizer finds 14,391 teacher rows whose prompts would be clipped at 160 tokens. The longest complete prompt plus answer is 361 tokens. Use a matched replay cap of 384 on the treatment and its topics21 control for a full-premise comparison. The cap changes the token budget, so fit and the tiny-host start/resume and paired 2B checks remain separate admission evidence. This repository contains data and CPU reader qualification; it does not select the production run.

## Rebuild

Run `python -B build.py --root LAB_TRAIN --fixtures MAIN/tools/lab-nn/tests/fixtures` and `python -B verify.py --root LAB_TRAIN --fixtures MAIN/tools/lab-nn/tests/fixtures` from this folder. `--source` optionally identifies a separate checkout of the four immutable teacher banks. `verify.py` checks exact provenance for every inserted row, preserves excluded lines byte for byte and enforces matched group and language counts, then repeats the build.

`audit_tokens.cpp` uses the actual Stage C `TextReader` with its normalization, tokenization and answer accounting. It takes the checkpoint/tokenizer directory, replay file path, token cap and concatenated exclusion file (the five fixture JSONL files plus the near sidecar). Build with the main repo's lab-nn include and test directories, `LABNN_VISION_TOKENIZER=1`, LibTorch headers/libraries, nlohmann JSON and PCRE2. `data/TOKEN-AUDIT.json` records the exact tokenizer identity and read counts.
