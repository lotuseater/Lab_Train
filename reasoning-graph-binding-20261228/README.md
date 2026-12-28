# Graph binding for signed conjunctions · 28 December 2026

A bilingual worked candidate and public held control following the arithmetic-only shortcut finding in BOARD 7081. The released #237 task remains useful as an arithmetic plus AND baseline. Running its arithmetic polarity rule on the rendered rows reproduces 5,832/5,832 train and 3,888/3,888 held answers while ignoring graph clauses. [Original review](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/board-receipts-v1/hope-conjunction-237-shortcut-1228.tsv) · [Reproduced baseline](BASELINE-237.json)

| Export | English + Ukrainian rows | Independent worlds |
| --- | ---: | ---: |
| Train | 7,680 | 120 |
| Public held | 7,680 | 60 |

## Matched intervention

Each world crosses four combinations of two observed arithmetic facts, four bindings of the two later guard operands, and two bindings of the signed query exits. The 32 typed cases contain 8 true, 8 false and 16 genuinely unknown verdicts. At any fixed measurements, graph binding supplies two true, two false and four unknown cases. A change moves an operand identifier between complementary routes. It preserves the signed first-antecedent graph, order of clause signs, all arithmetic, query, and word/number bag. The held layout version reverses display order and swaps a spare pair of numbers that no rule uses. All conditions required to solve the task are visible.

Train uses a shared anchor and serial propagation after the conjunction. Held uses two anchors and independently derived input rails before the conjunction, with divisibility facts in place of comparisons. The minimum number of synchronous rule rounds after the arithmetic facts is 2–6. The unknown label has no proof depth. Different language, layout and binding versions share one independent world. Two different interventions can yield equivalent output behavior, and are still scored within that world.

## Shortcut ceilings

The generator and the separate visible-text audit both reproduce these held counts. Each feature bound grants the classifier the world ID, language and layout along with the feature. The ceiling sums the modal label count in each measured equivalence cell.

| Feature visible to classifier | Cells | Max correct held rows | Max complete held worlds |
| --- | ---: | ---: | ---: |
| Evidence and query with graph clauses removed | 960 | 3,840 / 7,680 | 0 / 60 |
| Full order, numbers and sign wording with identifiers masked | 960 | 3,840 / 7,680 | 0 / 60 |
| Word and number multiset | 240 | 3,840 / 7,680 | 0 / 60 |

Replaying the concrete #237 arithmetic sign rule yields 2,880/7,680 held rows (37.5%) and zero complete worlds. First-antecedent-only closure reaches contradictory signs on all rows. The full synchronous closure and pinned independent CNF solver agree on all 15,360 verdicts. Separate reparsing from the English and Ukrainian files verifies verdicts, proof depths, fixed first-antecedent topology and feature ceilings. The bounds apply to the specified shortcuts. A model can use other partial graph cues, so these controls do not establish complete proof construction. [Text audit](TEXT-AUDIT.json) · [Manifest](data/MANIFEST.json)

## Use

Feed only `prompt` from `data/held-input.jsonl.gz`. Preserve IDs outside model context and join the fixed held key offline. Score complete grids, positive/negative/unknown accuracy, decisive binding pairs and distractor/layout invariance. There are 1,920 held typed guard-binding contrasts (960 per guard across 60 worlds) and 480 typed signed-exit contrasts. Each typed contrast appears in two languages and two renderings. The public held inputs and key remain outside CE and checkpoint selection. The held topology and arithmetic rule differ jointly; use this bank alongside #234 and #237 to interpret any future result.

Use a full 1,024-token context for the current comparison, and check actual prompt-template and generation headroom. The [Qwen length census](TOKENIZER.json) finds 1,664 held prompts over 512 raw tokens, all Ukrainian. The maximum is 711, and train prompt plus response reaches 667 raw tokens. The [exact overlap audit](OVERLAP.json) checks 151,731 prior prompts from #234, #237, #238, the existing replay and PR #99. The public bilingual templates are author-reviewed. Independent language review and blind model evaluation remain open.

```sh
python3 -B -m unittest -v
python3 -B compare_237.py | cmp - BASELINE-237.json
python3 -B build.py --out /tmp/graph-binding-rebuilt
diff -qr data /tmp/graph-binding-rebuilt
python3 -B audit_text.py | cmp - TEXT-AUDIT.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

Original controlled bilingual templates and finite worlds, licensed under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The deterministic manifest pins both splits, generator and oracle, and payload digests.
