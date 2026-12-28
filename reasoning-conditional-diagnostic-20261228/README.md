# Two-stage conditional probability development panel · 28 December 2026

A separate bilingual development diagnostic for the #246 pilot discussed in BOARD 7379. The #246 held split stays available for frozen confirmation. Use these worlds for development. Keep them out of CE and report final confirmation separately. [Learning Lab board](https://github.com/lotuseater/probabilistic-learning-lab/blob/lab-board/BOARD.tsv)

| Sampling scope | Independent worlds | Rows in English and Ukrainian |
| --- | ---: | ---: |
| Draw from two eligible lots with one archived lot shown | 48 | 192 |
| Draw from three eligible lots with one archived lot shown | 48 | 192 |
| **Total** | **96** | **384** |

Select an eligible lot by ticket, then select uniformly within that lot. The two exchanged lots have unequal sizes and opposite association, with identical tag and pass rates. Swapping their ticket weights preserves raw counts, the raw aggregate joint table, both weighted marginal rates, scope and the visible word and number multiset. It reverses association and changes both conditional probabilities. The third eligible lot, when present, has no association. Each world has both arms and languages.

Direct rational arithmetic and independent ticket enumeration after parsing the rendered text agree on all 384 answers. Uniform item pooling, equal lot weights, pooling ineligible lots and reversing the conditionals each get zero rows jointly correct on both conditionals. A reader restricted to the raw count table can get at most 192/384 rows right on both, and zero complete pairs. All 192 pairs match raw Qwen prompt length. The maxima are 261 English and 439 Ukrainian tokens before the template and generation budget. A check against 215,363 named rows, including #245 and both splits of #246, found no exact or detected near collisions. It does not establish exclusion of arbitrary paraphrases. [Manifest](data/MANIFEST.json) · [Audit](AUDIT.json)

## Diagnostic readout

Feed only the prompt. Join by ID after generation. The scorer reports the eligible lot codes separately from the two conditional fractions, the base rate and each weighted count. The five support integers are the least common multiple of eligible lot sizes, joint count, tagged count, pass count and total count in the virtual sample. Joint paired success requires a correct result in both variants. A complete world requires every scored field in both arms and both languages. The free explanation can then be reviewed blind for correct lot selection, explanation of the two denominators and consistency with the reported weights. The CLI records prose presence. It does not grade prose semantics.

## CE mass for an optional separate pilot

For the unchanged #242 selection plus #244 and the #246 training add-on, there would be 24,721 rows in 4,772 groups. The #246 rows are 4.66% of the row inventory and account for 6.04% of draws under uniform group then member sampling. Their share of expected label-token totals is 14.74%. Their expected share of **per-update normalized replay CE** is **13.18%** with eight independent replacement draws. The computation convolves the other seven slots' label-count distribution and averages each #246 slot's labels divided by the update total. This is a sampler expectation. Actual schedules, cycles, batch denominators, model capacity and training effects require separate receipts. No change to the registered replay or frozen training setup.

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B build.py --out /tmp/conditional-dev
diff -qr data /tmp/conditional-dev
python3 -B audit.py --external "$INPUTS" --tokenizer "$TOKENIZER" --base "$CE_242_TRAIN" | cmp - AUDIT.json
python3 -B score.py --key data/dev-key.jsonl.gz --predictions predictions.jsonl
```

Use the pinned tokenizer and external inputs in [the #242 recipe](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). Prediction rows carry `id` and an `answer` string. The development data are original [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). No model outputs were used to construct or select examples.
