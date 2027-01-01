# Bilingual unknown coverage audit and writer control

BOARD 14117 and 14133. The confirmed #478 word training bank used in the small #6608 study has no Ukrainian unknown rows. The production proof-varied train bank and the admitted #532 candidate do contain the class. The remaining gap is coverage across languages and across ordinary phrasing families.

## Audited exposure

Counts below are canonical **base answer tokens** in formal logic rows. Each true, false or unknown answer is one deployed Qwen token. The adjacent tables in `BANK-AUDIT.json` expose explicit source worlds and language families, plus separate named-premise proxies for legacy rows lacking a world ID.

| Formal source or reconstructed B2 draw | EN true | EN false | EN unknown | UK true | UK false | UK unknown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| #478 word train, 1,024 rows | 286 | 263 | 91 | 192 | 192 | 0 |
| Proof-varied #6375 / current formal C baseline, 39,530 rows | 4,316 | 5,748 | 6,357 | 1,792 | 1,536 | 1,792 |
| #532 admitted bank, 42,226 rows | 4,688 | 6,120 | 6,961 | 2,164 | 1,908 | 2,396 |
| #532 candidate tail only, 768 rows | 128 | 128 | 128 | 128 | 128 | 128 |
| #532 seed-0 uniform, 48,000 row slots | 5,318 | 6,974 | 7,901 | 2,461 | 2,172 | 2,636 |
| #532 seed-0 grouped, same slots | 5,297 | 6,946 | 7,979 | 2,632 | 2,365 | 2,867 |
| #532 seed-0 balanced IID, same slots | 5,297 | 6,958 | 7,969 | 2,632 | 2,353 | 2,877 |
| #551 optional cyclic supplement, 4,608 rows | 768 | 768 | 768 | 768 | 768 | 768 |

The three #532 schedules use the pinned #6590 sampler, seed 0 and BOARD 13992's exact first stress batch at 1,500 updates × 32. These counts describe rows shown to B2. They do not measure B2 answer cross-entropy or applied optimizer updates. For C, newline termination adds one label to each canonical answer when enabled. The saved C2B frozen-host parent in BOARD 14074 had replay disabled. A future joint-C winner and its realized sampling schedule still have to be pinned.

The separate topics21-logic-bridge replay audit used all six pinned exclusions, stride 1, the proposed 384-token cap, complete traversal, and Stage C's native text reader and replay layout through the answer split. It retained 91,298 rows in 75,327 groups. Across canonical standalone logic answers, English unknown has 4,931 groups and 9,862 retained labels. Ukrainian unknown has 4,084 groups and 8,456 retained labels. In the plain `logic` family alone, those counts are 410 groups and 820 labels for English versus 96 groups and 480 labels for Ukrainian. Within that Ukrainian family, unknown is rarer by group than yes/no (190/181) even though the longer localized answer supplies more labels. These are scoped canonical-answer counts. Other prose and long-form completions remain separate. The group-uniform projections in `REPLAY-AUDIT.json` are not actual draws.

## Independent follow-up to #556

Use the existing #556 #478-derived controls for the immediate writer comparison. Their English-only and bilingual arms have the same overall label dose and nearly equal measured prompt budgets. The independent supplement here uses 128 new worlds across eight ordinary settings, with separately authored English and Ukrainian versions. It tests underdetermination while the queried trait remains named in the rules. The three matched cases rotate observations across people while holding the question, rule text and word multiset fixed. Peers still supply definite evidence when the query is unknown. This is a different-world follow-up for testing transfer, with no overlapping named tasks, prompts or normalized prompt shapes in the scoped #478/#556/#532/#551 and published #545 inputs.

`data/train.jsonl.gz` contains 768 rows, 128 for each language/class combination. `data/WRITER-MATCH.json` selects either of two 512-row arms from that file. Each arm has four rows per world, two per language, the same formal task multiset in every world, 512 base answer tokens, 128 unknowns, 29,546 EN prompt tokens and 40,864 UK prompt tokens. The concentrated arm has 128 EN and zero UK unknowns. The bilingual arm has 64 EN and 64 UK unknowns. Use one arm at a time and preserve the same ordinary replay draws, writer initialization, batch schedule, newline policy and total dose. Report full free answers by class and language, false-definite errors, and complete worlds. Canonical writer targets are the English-normalized label words in both languages, matching the Native formal bank. The replay audit also counts localized responses and their actual token lengths.

## Qualification and use

An exhaustive Boolean truth table and the shared Native C++23 read path and exact solver agree on all 768 rows in each deployed slot. All prompts round-trip with no token collisions at fe000e3e, range 80–242 tokens. Match slots by the IDs in the writer manifest. Both arms use one answer token per example and one additional label if the same newline policy is enabled. Existing #480, #553 and sealed tests are unaffected and excluded from generation. This candidate changes neither catalog registration nor run configuration.

To reproduce the train member, run `python -B build.py --out NEW_DIR` from this directory, then compare with `data/train.jsonl.gz` and `data/TRAIN.json`. `qualify.py --help` describes the CPU Native and tokenizer binary inputs for regenerating the writer selection. The other audited source pins are recorded in the JSON receipts.
