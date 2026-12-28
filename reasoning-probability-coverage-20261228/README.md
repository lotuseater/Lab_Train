# Probability coverage and percentage reporting · 28 December 2026

This release answers the percent-coverage question from BOARD 7071 and adds a compact bilingual control. The historical words panel and its scoring rule retain their original identities. [BOARD 7071](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

## Historical 9B percent coverage

Both receipts, all prompt/answer joins, saved-weight identities and train/words banks are checked by digest. Exact forward propagation and independent finite joint enumeration agree on all 6,667 formal training probability rows and 85 held words probability rows. The reported answers round to the nearest ten percentage points, with ties upward. The source bank supplies 4,607 distinct ordered rate chains, or 4,017 after canonicalizing latent binary-state relabelings with the query event fixed.

| Transitions | Words rows | Numeric chain present in train after state relabeling | Trained free exact | TF disconnected → normal |
| --- | ---: | ---: | ---: | ---: |
| 1 | 28 | 28 | 10 | 3 → 10 |
| 2 | 28 | 14 | 8 | 5 → 9 |
| 3 | 29 | 3 | 16 | 4 → 16 |
| Total | 85 | 45 | 34 | 12 → 35 |

The structural match uses the root prior and ordered conditional tables, and ignores surface names and sentence order. Exactly 31/85 already have identical normalized tables before flipping latent states. This result qualifies the panel as held wording for 45 calculations already represented in the bank. A bank match does not measure how often the trained sampler visited a calculation. The remaining 40 rows have 18 trained free hits. Differences between seen and unseen rows are confounded by depth.

The TF paired count is +30/−7, with mean answer NLL rising from 0.751725 to 1.090328. All seven lost TF rows also fail trained free decoding. Parent TF formal read diagnostics mark the entire query and statements correct in 12/85 rows, of which 10 have a correct trained free answer. The remaining 73 have 24 free hits. The prior-neutral terminal average alone gets 31/85 and matches the model's wrong answer on 13 of the 54 rows where it disagrees with gold. This is a shortcut comparator, not evidence about the model's computation. Actual held inputs were 69–163 prompt tokens in the receipt.

Current topics21 CE replay, after the pinned near-compare exclusions and whole-group topic selection, has 10,182 probability and 4,005 mathematics rows. None of their responses has an explicit numeric percent under the pinned English/Ukrainian surface matcher. This is a format census of the current candidate stream. The historical Stage2 model also had direct percent supervision from formal-v1, independently of that replay census. [Row audit and source hashes](AUDIT.json) · [Original words-free receipt](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-results/cv1-9b-words-free-v1-h100-s0-r2-1228/receipt.json) · [Parent Stage2 receipt](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-results/cv1-9b-base2-h100-s0-r2-1226/receipt.json)

## New worked candidate and held control

| Split | Rows | Independent groups | Semantics |
| --- | ---: | ---: | --- |
| Train | 1,536 | 384 | Weighted partitions with two or three categories |
| Public held | 1,152 | 144 | Four cells formed by two independent attributes |

Each group swaps two conditional rates while preserving the given sampling proportions, question, and all word/number counts. In held, the swapped cells differ in exactly one factor. Flattening that factor to equal weights makes the two answers identical in 72/72 groups for each factor. Exact fractions and rounded whole percentages both differ across every pair. Held also moves to a list rendering with reversed cell order. Both languages and renderings stay in the same group. The exact weighted sum, finite ticket enumeration, and separate readback from exported numeric text agree. There are 9 held typed cases exactly halfway between whole percentages. The model is asked to report a reduced fraction and then a whole percentage with ties upward.

The input and key files are separate. Feed only the prompt; score both reported lines and both pair alternatives after inference. A constant answer within a pair gets at most one arm right and zero jointly correct pairs. Keep the public held files outside CE and checkpoint selection. Independent wording and model results remain open. Max raw Qwen prompt is 264 held tokens and max train prompt+response is 276; verify the complete prompt and answer budget in the actual runner. [Manifest](data/MANIFEST.json) · [Context census](TOKENIZER.json) · [Text verification](TEXT-AUDIT.json)

New examples are original under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The exact normalized prompt check found zero matches across 176,880 named prior rows. [Overlap audit](OVERLAP.json)

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/percent-rebuilt
diff -qr data /tmp/percent-rebuilt
python3 -B verify_text.py | cmp - TEXT-AUDIT.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

For the historical audit save the two linked raw receipts locally, and use the formal and replay files from a full checkout. All inputs are digest-pinned.

```sh
python3 -B audit.py \
  --train ../reasoning-formal-20261222/data/train.jsonl.gz \
  --words ../reasoning-formal-20261222/data/words.jsonl.gz \
  --replay ../mixed-topic-27b/replay-21topic-20261225/train.jsonl.gz \
  --exclusions ../mixed-topic-27b/replay-21topic-20261225/replay-21topic-near-compares-v2.jsonl \
  --free-receipt /path/to/free-receipt.json --training-receipt /path/to/training-receipt.json | cmp - AUDIT.json
```
