# Proof depth 6–9 bridge

This opt-in English/Ukrainian text CE pack fills the measured w72-longmix proof-depth gap from BOARD 11566/11592. The existing conjunction and deep-composition controls remain separate. There are 112 independent training worlds and 32 held worlds at each of depths 6, 7, 8 and 9. The total is 1,792 train prompts and 512 held prompts. Each world has two languages and an intact/broken pair. Intact conclusions are evenly split between true and false. Broken conclusions admit both assignments and are unknown. Use the existing independent long2/depth 13–17 tests for extrapolation.

A lexical edit swaps which person owns the enabling root versus an irrelevant trait. Both members preserve rule order, query, whitespace-token multiset and number of facts. The root occupies a later condition of the first conjunction. An independent visible-text parser validates bilingual correspondence, minimum synchronous proof depth, exact CNF labels, and disjoint rooted unfolded proof shapes. Train has one deep branch at the final conjunction; held requires two equally deep branches at that point, and uses distinct code ranges and rule wording. Depth, surface and topology here are controlled together, so a held deficit alone cannot identify its cause. The shortcut that keeps only the first antecedent gives zero complete pairs in either split.

Treat `group_id` as the unit of sampling and inference. Use only `prompt` with held generation and keep the key scorer-side. Score exact single labels, both intact/broken correct, and all variants by world. If comparing a same-budget continuation, draw whole world pairs with evenly spaced depth quotas; rotate depth and language across update windows. At the 448-world scale, one first pass of 32 worlds per depth exposes 128 worlds or 512 rows. For follow-up dose decisions, compare actual answer labels and retention against a matched control. The corpus fills a verified depth gap; it does not establish training sufficiency.

The local pinned Stage C reader retains full train examples at 1,024 and held examples at 1,536. This optional pack is longer than the current topics21 cap and should not enter the current Native mix without a separate fit/read qualification. The overlap receipt checks only named sources for exact normalized full prompts. The content is original synthetic civilian text under CC0-1.0.

```sh
python -B build.py --out /tmp/depth-bridge
diff -qr data /tmp/depth-bridge
python -B verify.py | cmp - AUDIT.json
```
