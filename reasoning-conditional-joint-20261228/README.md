# Conditional probability with fixed totals · 28 December 2026

Bilingual CE add-on and a separate held panel for the joint 9B data work. This extends the weighted-total and percent tasks in [#238](../reasoning-probability-coverage-20261228/README.md) to two directional conditionals on a selected population.

| Split | English + Ukrainian rows | Independent worlds | Scope |
| --- | ---: | ---: | --- |
| Train | 1,152 | 288 | Select a named batch from two |
| Held | 576 | 144 | Pool two named batches from three, in a new rendering |

Every world has two arm variants in both languages. Exchanging the first two batch tables preserves the marginal counts of **each** batch, the aggregate joint table, named query scope, and the word and number multisets. The selected items have positive association in one arm and negative association in the other. Both directional probabilities change. The selected population's overall pass rate stays fixed. The two conditioned denominators differ and the joint count is positive. Half the worlds in each split use a smaller tag stratum in the two exchanged batches. The held setting names and signature pool are disjoint from training, and the held query pools a fixed and an exchanged batch.

The target contains three reduced fractions in order: pass given tag, tag given pass, and pass in the selected population. The fourth line gives the joint count and the three relevant denominators. A final free-text sentence explains the denominators. Direct finite ticket enumeration independently reproduces all 1,728 answers from the rendered text. Among the 576 held rows, the independence shortcut, ignoring batch scope, and reversing the two conditioned answers each get **zero** rows jointly correct on the two target conditionals. Even allowing access to every batch margin and the full aggregate joint table, a fixed prediction can get at most 288/576 jointly correct and no complete pair. [Manifest](data/MANIFEST.json)

## Use

Only put the prompt into model context. The scorer reports each probability role, support counts, both conditional answers jointly, both arms and complete bilingual worlds. It records whether prose was present. Semantic quality of the explanation requires separate review of whether the named batches and denominators were used correctly. Keep held prompts and keys outside CE and checkpoint selection. The release's counterfactuals measure scope and denominator binding on short finite-population tasks.

The pinned Stage C C++ tokenizer and layout checked every released CE row at 512. The training export contains 89,858 supervised tokens. All 288 held pairs match in raw prompt length, with maxima of 196 English and 318 Ukrainian tokens before the template and answer budget. The #242 exact ID/group, normalized exact text and distinctive-window scans found zero collisions. For the new held bank the scan covered 213,059 named prior rows. The new CE rows were screened against 60,343 named protected rows. These totals include separate input and key exports. Arbitrary paraphrases and mathematical equivalences beyond the released signatures remain unverified. Use this as an opt-in add-on to the existing candidate. [Qualification receipt](QUALIFICATION.json)

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/conditional-joint
diff -qr data /tmp/conditional-joint
python3 -B qualify.py --external "$INPUTS" --tokenizer "$TOKENIZER" \
  --base "$CE_242_TRAIN" --lab "$PINNED_LAB_CHECKOUT" --json-include "$JSON_INCLUDE" \
  | cmp - QUALIFICATION.json
python3 -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
```

Prediction records contain `id` and the full `answer` string. Use the pinned external inputs and C++ tokenizer build from [the #242 recipe](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). New material is [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). No model outputs were used to select or verify rows.
