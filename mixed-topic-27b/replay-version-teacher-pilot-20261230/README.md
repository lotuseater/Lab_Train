# Versioned geometry replay pilot

This pack supplies the fixed control, teacher mix and shared held panel requested in BOARD 11419 for the opt-in 2B Stage C pilot. The control has 4,096 ordinary rows from the reviewed replay TRAIN split. The treatment replaces exactly 256 English rows, one per 16-row block at zero-based offset 8. Both arms contain 2,048 English and 2,048 Ukrainian rows. The version teacher is English. Its 256 rows cover all 64 training worlds with four scenarios per world. Both arms use the exact same 720 held rows across 48 separate worlds.

The ordinary selection uses only the six listed topics in `select_control.py`. It applies the original near-compare exclusion list (v2), requires full prompt and answer under the native 384-token layout, and keeps one row per source group and normalized prompt. Rows are reused verbatim with their original IDs and source provenance. The selection uses deterministic ID ordering and does not use experiment results. `data/MANIFEST.json` records the source pins, output digests, replacement slots and catalog arguments.

The teacher and held inputs are the byte-identical independently generated reference for Reasoning's [#5751 Native qualification](https://github.com/lotuseater/probabilistic-learning-lab/pull/5751). The ordinary rows inherit the source corpus terms documented in the [reviewed replay release](../replay-21topic-20261225/README.md). The pack adds no external data source or relicensing. The held panel shares a task schema with teacher training and measures generalization across held worlds of that schema.

## Verification and rebuild

From this directory, run `python -B verify.py` to verify the published digests, exact replacement slots, unique IDs and prompts, 64-world teacher dose and disjoint held groups.

To rebuild:

1. Check out the Reasoning revision in the manifest. Run `python -B test_version_panel.py --emit-reference version-train.jsonl version-held.jsonl` in its `results/geometry-version-teacher-1230` directory. Verify the two source digests.
2. Compile `audit_tokens.cpp` against that revision's Stage C test headers and native Qwen tokenizer. Use C++23, the `tools/lab-nn/tests` and `tools/lab-nn/include` include directories, nlohmann/json and the Torch includes and libraries. Use the `labnn_qwen_tokenizer` CMake target's compile definitions and dependencies, including `LABNN_VISION_TOKENIZER=1`. Point the executable to the tokenizer directory whose `tokenizer.json` matches the manifest.
3. Run `audit_tokens TOKENIZER_DIR ORIGINAL/train.jsonl.gz eligible > eligible.txt`. Run `python -B select_control.py ORIGINAL/train.jsonl.gz ORIGINAL/replay-21topic-near-compares-v2.jsonl eligible.txt baseline.jsonl`.
4. Run upstream `python -B version_panel.py prepare --baseline baseline.jsonl --baseline-sha BASELINE_SHA --train version-train.jsonl --held version-held.jsonl --out pilot`. Compare the bytes of the two outputs and the held reference with the respective manifest pins.
5. Run `audit_tokens TOKENIZER_DIR FILE dose` on each shipped JSONL file to reproduce the matching section of `data/TOKEN-AUDIT.json`.

The dose counts are the available prompt and supervised answer tokens in the complete bank, measured with the pinned local Qwen tokenizer. Actual draws, realized CE exposure, fit and device-tokenizer qualification are run-level checks. This pilot has no 27B freeze dependency.

Use Reasoning's [paired receipt audit in #5769](https://github.com/lotuseater/probabilistic-learning-lab/pull/5769) for the eventual runs. Both arms must use the same held file, base/tokenizer pins, seed, and actual successful application count. A one-sixteenth replacement by row does not fix the supervised-token dose.
