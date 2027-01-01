# Internal order switches for imagination pilots

Candidate synthetic development bank. Keep existing Stage C pins and running recipes unchanged. No use of the independent #457 panel. The switch task tests whether a system can trace a three-edge relation when endpoint evidence alone is uninformative. Success can still come from text alone. Demonstrating useful internal state requires matched training and state interventions.

## Reproduction

GCC 14.2, C++23, nlohmann/json 3.11.3, Linux. Generator adapts prompt, topological witness layouts and DFS from probabilistic-learning-lab tools/lab-nn/tests/scene_causal_order_bank.cpp. Use the archives for fixed bytes because std::shuffle can vary by implementation.

    gzip -dc train.jsonl.gz > train.jsonl
    gzip -dc valid.jsonl.gz > valid.jsonl
    sha256sum train.jsonl valid.jsonl
    g++ -std=c++23 -Wall -Wextra -fsanitize=undefined -fno-sanitize-recover=all audit.cpp -o audit
    ./audit train.jsonl
    ./audit valid.jsonl

For regeneration build switch.cpp with the same flags and run in a fresh directory. SHA256 of decompressed files in train then valid order

    5b5b910d0adef1a515f247f689cd82427d160c6cba93f28ff384ff536997c16b
    ebba8ef8574d4c3d0ee56efd3862317dccfe9dce11e0a4cc3270c2d6ba3a41af

## Why the additional panel

On Lab_Train #431 at a73ab2751df0a4aca265a1118fb66f135c8d7471, use only the query axis. Predict yes for an outgoing edge at A and incoming edge at B, else no for the opposite pattern, else unknown. Override to unknown when either endpoint has both directions and no direct edge links A and B. No intermediate node matching. The override was developed after inspecting a training failure. The original pilot held prompts were also inspected. This is a diagnostic of sufficiency, with no inference about which rule a model actually learned.

Run audit.cpp on the original candidates/causal-order-v1-20270101 files to repeat. The audit uses only question text for predictions and checks gold independently via transitive closure. Identifiers are used only for aggregation. Original audit used the corresponding JSON fields with scene removed.

| Bank | Closure correct | Endpoint correct | Affected rows correct | Worlds all four affected | Worlds all 16 |
|---|---:|---:|---:|---:|---:|
| #431 train |1024/1024|1024|256/256|64/64|64/64|
| #431 valid |512/512|512|128/128|32/32|32/32|
| Switch train |1024/1024|832|64/256|0/64|0/64|
| Switch valid |512/512|416|32/128|0/32|0/32|

Each world has two length-eight chains in nodes. Four immutable triples are reordered between fixed sources and sinks. The affected query compares centres of two triples. The variants place them in order, separate chains, opposite order, and original order with the other chain changed. The generator asserts identical endpoint neighbours and per-node directed degrees on the query axis. The other axis is fixed. Any deterministic predictor using only these invariant features gives the same answer for all four queries and can score at most two of four. The main endpoint rule scores one of four. Stable queries remain easy by design. Report affected quartets separately because the 12 stable rows dominate pooled accuracy.

The existing world scorer self-test passed on both generated files. No LibTorch parser test, new Native pin, model training, or generalization claim. The variant numbers indicate logical roles rather than single-edge deletions. The data use a small family of motifs and both splits have 16 nodes. Vary path lengths, topology and rendering in independent follow-up tests. For paired evaluation retain original prompts, compare own state with none, blank and matched donors, and check answer quality plus math and language retention. Do not expose diagnostic layouts, metadata or labels to the writer.
