# Essential conjunction · 28 December 2026

Bilingual worked training candidate and a public held challenge for signed conjunctions. The [chain-depth baseline](../reasoning-proof-panel-20261228/README.md) remains available as PR #234. Hope's independent audit found that dropping all but the first antecedent preserved #234's verdicts on all 19,008 rows. The present panel tests whether a later antecedent has a necessary effect. [BOARD 7043–7044](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

| Split | Bilingual rows | Independent worlds | Full CNF correct | Unary with conflict scored Unknown | Complete unary triplets |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 5,832 | 972 | 5,832 | 1,944 | 0/972 |
| Public held | 3,888 | 216 | 3,888 | 1,296 | 0/216 |

## The decisive edit

Each library, garden or studio problem gives two pairs of observed counts and two arithmetic tests. Each world has a positive, a negative and a genuinely unknown case. Starting from the unknown case, swapping the two counts within one measurement line yields the positive case. Swapping the counts in the other line instead yields the negative case. Rules, primary antecedents, other facts, query and rendered word/number multiset match in each contrast. Arithmetic tests hold or fail explicitly. The full CNF model admits both query assignments on unknown cases.

Training tests relative order and uses shared-anchor or serial signed gates. Held tests divisibility, uses distinct given anchors, and for depths 2–6 derives the second or third condition through separate signed chains. Held primary query antecedents are given at depth zero. The necessary later conditions set the minimum depth. Depth counts synchronous rule rounds after evaluating the visible arithmetic facts. Both determinate cases in a world have the declared proof depth, and the unknown case has no proof depth. Held base, renamed and relaid-out prompts are evaluated as matched versions of the same group. Each depth/domain cell contains 54 train and 12 held worlds. Each split retains whole worlds, including both languages.

## Audit

The full signed closure checks exact minimum proof depth. The independently implemented CNF/DPLL solver from #234 is reused at its pinned digest. A separate parser rebuilds the constraints from the actual exported English and Ukrainian text and independently obtains the same verdict and depth wherever applicable. The build validates every contrast. The slot audit drops one numbered rule position at a time and checks the signed query sets. Removing the changed position erases all 432 held contrasts, with 216 at the second slot and 216 at the third. Train has 1,944 erased contrasts, 1,392 at the second slot and 552 at the third.

First-antecedent-only closure reaches both signs on **every row**. A projection that returns a single fixed label for that identical signed mask can get at most one of three answers correct in each world. The table reports the concrete policy that maps this conflict to Unknown. The unary relaxation produces a contradiction where the full consistent unknown admits both outcomes in separate valuations. [Manifest and ablation counts](data/MANIFEST.json) · [Reparsed export results](TEXT-AUDIT.json)

No normalized prompt matches among 139,323 checked rows from #234 train/held, PR #99 train/dev, and the current topics21 replay. [Overlap audit](OVERLAP.json)

## Use and reproduce

- Feed only `prompt` from `data/held-input.jsonl.gz` to the model. Keep `id` outside the model to join raw outputs with the key. The scorer counts exact first-line answers, both answers in each decisive pair, complete three-answer groups and agreement across renderings. Use worlds as the independent units, including when estimating uncertainty.
- Keep this public held bank and its key outside training and checkpoint selection. Preserve the version and first-line scoring rule across future comparisons. Use the two panels side by side for aggregate chain and conjunction measures. Distinct arithmetic and topology in this held split measure transfer jointly. The synthetic public evidence does not establish either component of a future model's error in isolation.
- The pinned Qwen3.5-9B tokenizer found 255 held prompts longer than 512 raw tokens, all Ukrainian. The longest held prompt is 654 tokens. The longest train prompt plus response is 527 tokens. Use at least 1,024 total context for the current held evaluation and verify the actual renderer, delimiters, answer budget and premise retention before scoring. [Token census](TOKENIZER.json) · [Held length strata](LENGTH-BY-DEPTH.json)

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/conjunction-rebuilt
diff -qr data /tmp/conjunction-rebuilt
python3 -B audit_text.py | cmp - TEXT-AUDIT.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

For the optional context census, use `tokenizers==0.22.1` and the public [Qwen3.5-9B tokenizer](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/tokenizer.json) pinned by SHA-256. Run `audit_text.py --tokenizer /path/to/tokenizer.json` for held strata, or `../reasoning-proof-panel-20261228/token_counts.py /path/to/tokenizer.json --data data` for train and held totals. The standard-library build pins original source, split and payload hashes. The release is [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Examples are authored controlled-language arithmetic. Independent bilingual review and blind confirmation remain open. No checkpoint was evaluated.
