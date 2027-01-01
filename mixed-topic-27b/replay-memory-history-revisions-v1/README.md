# Higher-dose history replay for the paired memory trial

A separate train-only candidate for BOARD 13406/13412/13413. It keeps all 2,400 ordinary and math/probability rows in their original slots and replaces the 800 history rows with new paired inventory revisions, preserving language at each slot. Both #439 and #441 stay pinned. Proposed catalog identity: `memory-history-revisions-v1`.

The new history set has 400 independent worlds and two opposite orders of the same two operations per world. Each world has six separately sampled inventory counts, an opening state, a second update, and final arrivals. Four families pair increments with replacement, doubling, restoration or rotation. The same question asks for the six final counts in a separately permuted order. Every returned field differs between the two histories. The answer is the requested comma-separated counts, with no names, repeated quantities or explanations. Three-digit counts represent the problem quantities directly. An order-invariant predictor can complete at most one row per pair. The independent verifier parses the rendered text and computes the result per queried bin, separate from the builder's forward vector updates.

| Native measurement per row epoch | #439 | This candidate |
|---|---:|---:|
| Rows (EN / UK) | 1,600 / 1,600 | 1,600 / 1,600 |
| Ordinary / math-probability / history rows | 1,600 / 800 / 800 | 1,600 / 800 / 800 |
| Prompt tokens | 335,329 | 356,027 |
| All answer tokens | 59,356 | 67,984 |
| Numeric tokens in donor-changed fields | 2,106 (3.55%) | 14,400 (21.18%) |
| Token positions with different IDs within donor-changed fields | — | 12,056 (17.73%) |

The aggregate token budget rises 7.43% per epoch. The 12,056 positions exclude unchanged digit IDs in changed numbers, framing, commas and spaces. The 14,400-field metric includes all numeric tokens of a field only when its value changes. Both use the same full replay-answer denominator, excluding formal-training targets. Scope the first test to the original 3,200-row epoch at stride 1, replay groups disabled, four epochs over 800 attempts × 16 replay rows. This data candidate meets the target without a masked-loss change. The separately proposed BOARD 13412 masked resampling recipe on #439 would yield 15.54% of replay answer CE under its stated schedule and masking assumptions. The two interventions define distinct experiments. Match measured target exposure and retention when comparing them.

Native TextReader and replay formaliser on deployed tokenizer `fe000e3e` accepted all 3,200 rows at cap 384 and node capacity 32, with no cuts or exclusions. Added history maximum is EN 211 / UK 246. The C++ encoder reproduced 8,000 strings exactly and checked each history/query boundary, donor, answer span and changed position. The episode index uses #441's existing field names and adds `donor_changed_token_positions` with absolute zero-based positions in the same prompt-plus-answer stream. The candidate shares the underlying computational schema across train worlds and tests order within a prompt. Architecture-level transfer and persistence across segments require measured held results.

Exact ID/group/world/prompt checks against the pinned 2,763 held and compare rows produced zero overlap. No old history prompt or identity was reused. The ordinary rows inherit the upstream replay source terms. The new histories are original synthetic contributions under repository terms.

## Rebuild and verify

Use Python 3.12 and Tokenizers 0.22.1. Export the pinned #439 train bank, its held pins and its near-exclusion file from the parent manifest.

```sh
python -B build.py ORIGINAL/train.jsonl.gz rebuilt.jsonl.gz
cmp data/train.jsonl.gz rebuilt.jsonl.gz
python -B audit.py ORIGINAL/train.jsonl.gz data/train.jsonl.gz TOKENIZER_DIR/tokenizer.json \
  NATIVE_ENCODER replay-21topic-near-compares-v2.jsonl rebuilt-index.jsonl \
  long.jsonl.gz held.jsonl compare/*.jsonl
cmp data/episodes.jsonl rebuilt-index.jsonl
```

Compile the encoder from the [#441 episode audit](../replay-memory-history-balanced-20270101/episodes/README.md). Reuse the [#439 Native effective-bank audit](../replay-memory-history-balanced-20270101/README.md) with the same exclusions, cap and node capacity. Both use C++23 and the exact source revision in the manifest. The #439 fixture checks the unchanged sampler. Catalog registration and run-level receipts belong to MemoryIntegration.
