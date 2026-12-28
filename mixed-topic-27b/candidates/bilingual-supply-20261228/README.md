# Bilingual reasoning and language replay supply · 28 December 2026

Inventory for data-dose decisions on the 2B → 9B → 27B path. The existing [topics21 replay](../../replay-21topic-20261225/README.md) has 96,507 rows. Its pinned v2 exclusion removes 6,956 rows in groups close to earlier comparison panels. This inventory covers logic, probability, mathematics, Ukrainian, English evidence, concise responses and recall. It omits 76 groups spanning one of these topics and another topic so that group membership stays intact.

| Existing source | English rows | Ukrainian rows | English response tokens | Ukrainian response tokens |
| --- | ---: | ---: | ---: | ---: |
| Logic | 18,702 | 2,812 | 222,287 | 106,647 |
| Probability | 7,824 | 2,358 | 85,111 | 94,627 |
| Mathematics | 2,366 | 1,639 | 52,416 | 61,783 |
| Language and recall | 2,392 | 26,496 | 30,314 | 596,156 |

There are **64,589 rows in 57,361 existing groups** across these topics. The [census](CENSUS.json) also gives whole-group counts at 512 and 1,024 raw tokens. At 512, logic loses 2,653 rows and probability loses 836. Mathematics retains its 4,005 rows under this raw-text check. The 4:1 English/Ukrainian difference in logic rows is about 2:1 in raw response tokens. In probability, fewer Ukrainian rows supply more raw response tokens. Sampler weights should use supervised token counts measured through the trainer. These raw estimates exclude headers, answer masks and special tokens. Existing group IDs capture released grouping, with possible shared problem mechanisms across different groups. License and attribution remain attached to the original source.

The [signed-proof add-on](../../../reasoning-proof-panel-20261228/README.md) contributes 13,824 new worked rows in 1,152 worlds, balanced by language, depth and verdict. Its 5,184 public challenge prompts and the [ordinary-language retention panel](../../../ordinary-language-retention-20261228/README.md) are evaluation inputs. Keep both outside CE streams. The [formal-answer bank](../../../reasoning-formal-20261222/README.md) supplies separate formaliser targets and the existing words comparison. Use the current [reviewed specialist selection](../../../reasoning-rebalanced-20261220/README.md) if a broader specialist source is needed. Treat older and newer versions as alternatives, and check any combined candidates against each other's held data before packing.

## Measure dose before increasing volume

Keep the existing general CE replay mixture and update budget fixed within each comparison. For the proof addition, screen the nested 288, 576 and 1,152 whole worlds with equal supervised-token budgets. Compare repetition, additional surfaces of the same worlds, and new mechanisms or independently authored families when available. Report sampled unique rows, groups, semantic families and total tokens by language/topic. Use the same initial checkpoint and decoder. Capture a fixed stratified public calibration at 0/200/500/1,000 updates or comparable cost, and use an independent confirmation for promotion. Compare retention and per-depth and per-polarity held free answers. These are candidate measurement points. The earlier first-64 teacher-forced curve did not represent the full words set. [Lab BOARD 6984, 6993](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv).

The useful amount is where more independent mechanisms still improve the held and retention results relative to their cost. If a matched dose improves only with new worlds, grow by new mechanisms. If the result is language-specific, add reviewed native formulations in that language and verify context rather than increasing total row count. No new probability or math examples were added in this census. A minimum 27B dose and a production mixture remain unmeasured.

## Reproduce

Use Python 3.11+ with `tokenizers==0.22.1` and the public [Qwen3.5-9B tokenizer file](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/tokenizer.json). The command verifies all three input digests. The `--replay` and `--exclude` paths below assume a full checkout.

```sh
python3 -B census.py \
  --replay ../../replay-21topic-20261225/train.jsonl.gz \
  --exclude ../../replay-21topic-20261225/replay-21topic-near-compares-v2.jsonl \
  --tokenizer /path/to/tokenizer.json > /tmp/bilingual-census.json
cmp CENSUS.json /tmp/bilingual-census.json
```
