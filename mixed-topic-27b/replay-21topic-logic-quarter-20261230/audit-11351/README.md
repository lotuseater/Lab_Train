# BOARD 11351 replay quantity and source-world audit

Both packed inputs have 96,507 raw and 89,508 eligible rows under the same topics21 exclusions. The tokenizer is the pinned Qwen snapshot from #379. The native scan uses Stage C's text reader, kept prompt, decoder and statement/token layout at the production 512-token cap, with no model or GPU.

| Measurement | Topics21 | #379 logic mix |
| --- | ---: | ---: |
| Raw prompt or response with an ASCII digit run > 1,000,000 | 978 | 819 |
| Eligible prompt or response with an ASCII digit run > 1,000,000 | 689 | 530 |
| Kept native prompt statement with a parsed value > 1,000,000 | 233 | 181 |
| Kept native prompt statement with a parsed value ≥ 1,000,000 | 245 | 192 |
| Kept native prompt question with a parsed value ≥ 1,000,000 | 5 | 4 |
| Kept sequence tokens | 18,124,078 | 18,923,095 |
| Kept answer tokens | 2,577,180 | 1,954,455 |

The inclusive threshold covers the known failure at exactly 1,000,000. Both raw and native screens are lexical: the raw check may count identifiers, digit runs in decimals, or code. Native parsing recognizes digit runs of up to nine characters and marks longer runs invalid. The native statement count excludes numbers found only in the question or response. There are no file, text or token-layout skips after the existing exclusions. This audit does not measure actual values predicted by the neural reader or the behavior of its optimizer.

## Whole-group removal counterfactual

Removing every eligible group with a native statement at or above one million removes 245 rows from topics21 and 192 from the logic mix. All 19 original topics remain, as do all four teacher topics in the logic mix. The largest share change is C++: 3,647 → 3,459 rows (−0.199 percentage points) for topics21 and 3,122 → 2,976 (−0.156 points) for the logic mix. EN/UK row counts become 47,215/42,048 and 47,263/42,053, respectively. Broader raw scanning removes 701 or 541 rows, with larger C++ shifts (−0.533 or −0.421 pp). The report contains every topic's counts. This is a data counterfactual. Neither stored replay pack nor any run is altered.

## Held group lineage

Every one of the 22,377 replacement rows resolves to a training-only source ID and matches its original prompt and answer. The used source rows span **672 train worlds and 284 held worlds across the four banks**, with zero intersection on the bank-scoped source IDs. The replay group ID is a sampling slot and is not used for this proof. Across all four banks, no normalized held evidence is exactly present in training evidence or in a legacy topics21 prompt line. All 1,248 distinct held evidence forms have at least one numbered entity anchor; none of their 772 distinct anchors appears in the new training evidence or legacy topics21 prompts. This covers paraphrases retaining a checked anchor. The baseline lacks a shared semantic-world key for arbitrary renamed paraphrases.

## Reproduce

Build `native_number_scan.cpp` as the adjacent `audit_tokens.cpp` (main's lab-nn include and test directories, LibTorch, nlohmann JSON and `LABNN_VISION_TOKENIZER=1`). Pass tokenizer directory, gzip pack, combined exclusion JSONL, and an output TSV path. Save stdout as `11351-baseline.native.json` or `11351-logic.native.json` and the TSV as the corresponding `11351-baseline.hits.tsv` or `11351-logic.hits.tsv`. The combined exclusions are the five fixture files listed in `build.py` and the near-v2 sidecar.

Then run `python -B summarize.py --root LAB_TRAIN --source LOGIC_BANK_CHECKOUT --fixtures MAIN/tools/lab-nn/tests/fixtures --native-output OUTPUT_DIR`. The combined report is `RESULT.json`.
