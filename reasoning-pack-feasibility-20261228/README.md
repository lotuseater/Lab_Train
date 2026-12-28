# Bounded pack choice in English and Ukrainian

A customer needs a quantity within an inclusive range, buys whole packs, and faces a stock limit for each type. The answer is the minimum bill, the number of equally cheap selections, and any one such selection. Some requests are infeasible. The tasks are original and released under CC0-1.0.

| Split | Independent worlds | Rows | Pack types | Settings |
| --- | ---: | ---: | ---: | --- |
| CE candidate | 192 | 768 | 2 | Paper workshop, plant labels, craft supplies |
| Held | 96 | 384 | 3 | Beads, library bookmarks, tile samples |

Every world has two stock assignments in both languages. Swapping the first two stock counts preserves the prompt's token multiset under word and punctuation splitting. Pack sizes, prices, the quantity bounds, and any third stock count stay fixed. The three strata change feasibility, minimum price, or the optimal set at equal minimum price. Held has 66, 66 and 60 pairs respectively, counting languages separately. Six held pairs permit the same complete answer because their optimal sets overlap and their sizes match. Held has 66 infeasible and 70 tied rows.

Cartesian enumeration computes the key. A bounded knapsack recurrence checks each answer after independently parsing its rendered prompt. Train and held use disjoint situation families and world IDs, different pack counts and different orders of numeric fields within a record. The benchmark is synthetic and deliberately tests transfer across this change. Its scores do not measure general language quality.

| Held comparator | Correct |
| --- | ---: |
| Exact oracles, all optimal plans and cost | 384/384 |
| Drop all stock limits, exact cost and optimal set | 98/384 |
| Drop the upper bound, exact cost and optimal set | 282/384 |
| Choose the most packs of the lowest unit-price type among feasible plans, cost and one plan only | 338/384 |

The last comparator has access to the feasible set and breaks ties by overall cost. It receives credit on infeasible cases and does not predict the tie count. The high result indicates that cost and one plan alone often fail to separate the heuristic from the exact solution.

Feed only `data/train.jsonl.gz` to CE. Give evaluators `data/held-input.jsonl.gz` as prompts and keep `data/held-key.jsonl.gz` in the scorer. Every prediction is an object with `id` and `answer`. The first three answer lines contain the bill, tie count and pack counts, with `-`, `0`, `-` for infeasible cases. The scorer accepts any exact minimizing vector and reports prose presence separately from correctness. Report both-arm pairs and four-row worlds alongside row metrics.

```sh
python -B build.py
python -B -m unittest -v
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

`data/MANIFEST.json` records provenance, row counts and compressed-file SHA-256 checksums. `QUALIFICATION.json` reports screening against the named earlier banks and the native Stage C 512-token reader. Reproduce the CPU audit with the pinned #242 tokenizer, materialized CE base, source bank inputs and native source revision listed by that release. Run `python -B qualify.py --help` for the paths. There is no model or learning-curve result.
