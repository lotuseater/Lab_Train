# Balanced history-dependent EN/UK and math replay

Training-only replay for the post-A/B2/C LSTM ON/OFF trial requested in BOARD 13377. The proposed catalog name is `memory-history-balanced-v1`. Use one identical replay pack, token dose, seed and draw order in both arms. This release supplies the pinned data and CPU verification. MemoryIntegration owns the Native catalog integration and run receipt.

Each language contributes 1,600 rows: 800 ordinary text, 400 math/probability and 400 ordered histories. The 800 history rows make 400 two-member groups. Within each pair the literal question, entities, initial state and event multiset are identical. Two noncommuting events swap positions while distractor positions stay fixed. The questions ask for the two final inventories. A predictor ignoring event order can solve at most one member per pair. The independent verifier parses each rendered event and computes the totals in reverse, while the builder applies events forward. This tests the use of ordered facts inside a single complete prompt. It supplies no cross-example recurrent state or evidence that any model learns to use memory.

| Scope | Rows | Answer tokens per epoch |
|---|---:|---:|
| English | 1,600 | 22,642 |
| Ukrainian | 1,600 | 36,714 |
| Math/probability, both languages | 800 | 20,170 |
| History, both languages | 800 | 14,572 |
| Total | 3,200 | 59,356 |

History contributes **24.55%** of real supervised answer tokens. The numerator counts complete Native answer spans for history-dependent rows, including answer wording and excluding prompts. Equal row counts yield 38.15% English and 61.85% Ukrainian answer tokens. The C++23 CPU reader and formaliser accepted all 3,200 examples with 384 tokens, answer cap 192, and node capacity 32. Longest history: EN 133 and UK 219 tokens. Maximum across the pack: 384 tokens and 23 statement/question slots. Zero dropped, excluded, unsplit or truncated rows.

Use row epochs with stride 1 and group sampling disabled. Native's row sampler visits all 3,200 accepted rows each epoch. At 800 × 16 it draws four full epochs, including both members of each history group. This is a schedule for 800 attempts. Successful update exposure must come from the run receipt if steps are skipped or interrupted.

The 2,400 ordinary examples preserve reviewed source rows and IDs, drawn from 2,400 distinct groups in the listed topics. Existing source terms are those of the [reviewed source replay](../replay-21topic-logic-bridge-20261230/README.md); new histories are original synthetic training data contributed under the repository's terms. Exact SHA-256 pins cover the source, near exclusions, five standard compare fixtures, #385 held and Long256. There are zero exact ID, group/world or normalized-prompt matches with those 2,763 checked held/compare rows and zero matches to exclusion IDs. Long256 is byte-identical in W72 and the expanded A bank. These are exact checks, with the existing near-exclusion mask applied to the ordinary source. Generalization to different historical task families requires held evaluation.

## Reproduce

Use Python 3.12 with Tokenizers 0.22.1. Export the input files from the commits in `data/MANIFEST.json`, preserving their basenames. Keep the fixtures in `compare/`.

```sh
python -B build.py tokenizer.json SOURCE/train.jsonl.gz \
    replay-21topic-near-compares-v2.jsonl held.jsonl rebuilt.jsonl \
    --held long.jsonl.gz compare/*.jsonl
cmp rebuilt.jsonl <(gzip -dc data/train.jsonl.gz)
python -B verify.py data/train.jsonl.gz SOURCE/train.jsonl.gz \
    replay-21topic-near-compares-v2.jsonl held.jsonl long.jsonl.gz compare/*.jsonl
```

Use `bash compile-native.sh LAB_NN LIBTORCH NLOHMANN_INCLUDE` with the pinned lab source. Concatenate the near exclusions and five compare fixtures into `exclusions.jsonl`. Run `./audit_native TOKENIZER_DIR data/train.jsonl.gz exclusions.jsonl 32`. The audit uses the production TextReader, Qwen callbacks, replay formaliser, and effective-identity code. To check the four permutations, compile `audit_epoch.cpp` as C++23 with the same `lab-nn/include` directory and execute it. CPU checks used GCC 14.2 and LibTorch 2.16.0+cpu.
