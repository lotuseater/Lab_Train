# Transfer counts and event attribution · 28 December 2026

This release follows the three historical integer regressions identified in BOARD 7071. It audits the existing 9B words inputs and supplies a separate bilingual control for sender/receiver direction and item binding. [Board audit request](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

## Historical 9B coverage

The pinned free and parent receipts, saved groups and ordered input rows match the same formal bank. A full two-account ledger and independent target-only signed projection reproduce all 6,666 training count answers and all 85 held integer answers. None of the 85 held rows repeats the same ordered ledger after renaming. Twelve repeat the target's arithmetic multiset after ignoring event order. Ignoring transfers or reversing every transfer each score 21/85, because the net transfer contribution cancels on those rows.

Trained free generation scores **61/85**, versus **1/85** original. The teacher-forced disconnected → normal comparison is **15 → 61** (+49/−3). The parent teacher-forced formal reader missed **25/134** transfer records, **1/103** losses, **0/196** finds and **0/170** opening balances. At indices **29, 35 and 98**, each harmful row has exactly one wrong `c_give` record and a correct query. The receipt exposes the statement correctness bit, so it identifies a transfer mismatch without resolving which field was wrong. Free answers are correct on **59/60** rows with a complete parent formal read and **2/25** other rows. This is a descriptive comparison of observed outputs on the same bank. [Audit and row-level evidence](HISTORICAL.json) · [Free receipt](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-results/cv1-9b-words-free-v1-h100-s0-r2-1228/receipt.json) · [Stage2 parent](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-results/cv1-9b-base2-h100-s0-r2-1226/receipt.json)

## Bilingual control

| Split | Rows | Independent worlds | Events per question |
| --- | ---: | ---: | ---: |
| Train | 2,304 | 144 | Six transfers between three counters |
| Public held | 1,536 | 48 | Eight transfers between four depots |

Every world crosses three independent edits. Reversing the focal transfer changes its contribution sign. Swapping the item tags on two records of unequal quantities changes which transfer contributes. Reversing an unrelated transfer preserves the target count and trace. The complete eight-row grid has four distinct count targets with identical word and number multisets. Both languages and held prose/table versions remain in the same group. The build verifies conservation, nonnegative balances and an independent target-only equation. The text verifier reconstructs balances and per-event changes directly from every exported prompt. [Manifest](data/MANIFEST.json) · [Text audit](TEXT-AUDIT.json)

A bag-based predictor has a 25% row ceiling on each split. A predictor that can see direction but ignores item tags, or sees item tags but ignores direction, has a 50% row ceiling in the respective typed controls. Every independent world has conflicting answers under each of these feature restrictions, so complete-world accuracy is zero. A simple signed sum over the correct addressed events remains sufficient. The panel measures reading and allocating the correct events and basic arithmetic.

## Use and reproduce

Feed only the prompt to the model. The fixed response format is a count on the first nonblank line, then one signed delta per numbered transfer on the second. Zero indicates the transfer did not affect the queried owner and item. The scorer tracks final count, complete event trace, both outcomes of each interface edit, invariance under irrelevant edits, and complete independent worlds. Keep held inputs and the scoring key outside CE and checkpoint selection. Use the same decoding on all variants. The new controlled data do not provide a trained-model result.

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/transfer-rebuilt
diff -qr data /tmp/transfer-rebuilt
python3 -B verify_text.py | cmp - TEXT-AUDIT.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

For the historical audit use the raw receipts linked above with the unchanged formal-v1 bank. The program reuses #238's receipt and input-binding checks.

```sh
python3 -B audit_words.py \
  --train ../reasoning-formal-20261222/data/train.jsonl.gz \
  --words ../reasoning-formal-20261222/data/words.jsonl.gz \
  --free-receipt /path/to/free-receipt.json --training-receipt /path/to/training-receipt.json | cmp - HISTORICAL.json
```

Zero normalized prompt matches against 171,120 named prior rows. Raw Qwen length reaches 373 held tokens and 345 for train including response. Use a 512-token or larger context after verifying the template and answer allowance. Original controlled civilian material, [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Overlap](OVERLAP.json) · [Tokenizer census](TOKENIZER.json)
