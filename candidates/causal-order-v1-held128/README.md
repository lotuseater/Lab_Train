# Independent 128-world causal-order held panel

Held-only extension for BOARD 13463. The #431 engineering train and prior held files remain pinned. This extension uses 128 new synthetic worlds, four new graph families and 2,048 rows. It inherits the `causal-order-v1` SceneRows wire format so the evaluator can compare against the engineering pilot. The existing training catalog and its #431 pins remain unchanged. Use this file only with a separate explicit evaluation pin.

| Count | Value |
| --- | ---: |
| Independent worlds | 128 |
| EN / UK worlds | 64 / 64 |
| Rows per world | 16 |
| EN / UK rows | 1,024 / 1,024 |
| Yes / no / unknown per language | 352 / 352 / 320 |
| Answer-changing affected contrasts | 256 |
| Answer-stable control contrasts | 1,280 |

Each world has four premise versions and four fixed questions. The versions are root, deletion of an essential edge, opposite-order insertion after deletion, and sham deletion of a redundant edge. The questions are the affected relation, the same-axis sham control, the other-axis stable decided relation and a stable unknown. The affected answer becomes unknown after deletion and reverses after opposite-order insertion. The other three questions hold their answer across all four versions. The flip is transitive. Its decisive inverse is never a directly supplied queried edge.

The new root affected paths have length three in 96 worlds and length four in 32 worlds. All #431 root affected paths have length two. This separates the role-labelled root graph templates up to renaming or axis mirroring. Four motifs, two languages, two affected axes, both query orientations and four repeats form the fixed design. World IDs, seeds, symbols, prompts and diagnostic layouts were checked against both #431 splits. English and Ukrainian apply to the natural-language instruction. The machine-readable relation vocabulary and yes/no/unknown options are fixed across languages. The English and Ukrainian rows belong to separate worlds.

The builder uses forward reachability for labels and randomized topological placement for diagnostic witnesses. An independent min-plus matrix audit checks each answer, both axes for cycles, each explicit geometric margin, all paired edits and the two opposite witness placements for unknown. Native C++23 SceneRows plus the named-order teacher accepted every row without dropping slots and qualified 640 unknown witnesses and 1,024 transitive labels. The deployed 2B/9B tokenizer reproduced all 2,048 prompts exactly, with maxima of 461 EN and 482 UK prompt tokens before wrapper or answer tokens.

In evaluation expose only normal model inputs from the harness. Keep the metadata, `video`, variant IDs, labels and diagnostic witness coordinates out of the writer, including when the row reader needs them for scoring. Group inference by world. Report complete affected world accuracy and stable/sham guard outcomes. Stratify by language and family, and preserve own/blank/donor distinctions if comparing imagination arms. Treat the 16 rows within a world as correlated. These synthetic graphs provide no evidence of model quality until evaluated. No model, training or queue run was performed.

## Rebuild and verify

The panel is synthetic and freely reusable. Python 3.12 builds the exact artifacts. Use the original adjacent #431 split files for the independent audit.

```sh
python -B build.py rebuilt.jsonl rebuilt-worlds.jsonl
cmp rebuilt.jsonl data/held.jsonl
cmp rebuilt-worlds.jsonl data/worlds.jsonl
python -B verify.py data/held.jsonl data/worlds.jsonl \
    ../causal-order-v1-20270101/train.jsonl ../causal-order-v1-20270101/valid.jsonl
bash compile-native.sh LAB_NN LIBTORCH NLOHMANN_INCLUDE
./native data/held.jsonl
```

Native checks used GCC 14.2 and LibTorch 2.16.0+cpu at the exact Lab revision in the manifest. `TOKEN-AUDIT.json` records the [#441 Native JSONL encoder](../../mixed-topic-27b/replay-memory-history-balanced-20270101/episodes/encode_native.cpp) run on the two decoded language groups. Incorrect label mutations were rejected by the independent and Native checks.
