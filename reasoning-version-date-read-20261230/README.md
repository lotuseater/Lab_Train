# Bilingual version-date read panel

A held-only diagnostic for the date and content separation in BOARD 11451, 11454 and 11464. Read a synthetic library catalogue and return the figure and source year for the requested branch and field, as of the inclusive cutoff. Each query has eligible wrong-branch and wrong-field records, including queries where the true key has no eligible record. A matching record's year is part of the answer.

| Factor | Crossed values |
| --- | --- |
| Matching versions | 3 or 7, with 32 independent worlds at each depth |
| Language | English, Ukrainian |
| Record order | Fixed shuffle, exact reversal |
| Year axis | Original years, every date shifted by +100 |
| Cutoff | Before first eligible, exactly first, strictly between the last two, exactly latest |

The panel has **2,048 rows in 64 worlds**. Each world contributes 32 dependent rows. Date shift leaves text structure, values, record order and gold eligibility unchanged. The two order variants contain the exact same records. The +100 control changes absolute year tokens, not interval lengths or century-boundary behavior. The source only uses year-granularity figures and has no same-key duplicate years, withdrawals, or conflicts. It complements the bilingual [as-of ledger](../reasoning-asof-ledger-versions-20261228/README.md), which tests those other cases.

Send `context + "\n\n" + question` as a single user message. Use only `held-input.jsonl.gz` during generation. Responses must contain `VALUE YEAR` or `NONE`. A separate key stores the supporting year and value. Each prediction is a JSONL object with `id` and `answer`. Keep the key scorer-side. Report exact rows, both correct across each paired year shift, all four cutoffs correct, and strict world accuracy. Any confidence interval should cluster by the base world. For a common context budget, all prompts fit 768 tokens with a 32-token output reserve under the pinned Qwen3.5-9B no-thinking template (max 697 input tokens).

The independent SQL oracle parses the actual bilingual prompts. All 2,048 generated answers match it. Ignoring the cutoff gives 512/2,048 exact rows, ignoring the field 1,416/2,048, ignoring the branch 824/2,048, and taking the last eligible mention 1,312/2,048. All four controls get 0/64 strict worlds. The SQL baselines break date ties by greatest value; they are controls, not upper bounds on strategies that ignore the field or branch. No model was evaluated. The exact normalized overlap receipt covers the six named sources in `OVERLAP.json`; it does not measure paraphrase collisions.

```sh
python -B build.py --out /tmp/version-date-read
diff -qr data /tmp/version-date-read
python -B verify.py | cmp - SHORTCUTS.json
python -B verify.py --predictions predictions.jsonl
python -B context_budget.py TOKENIZER_JSON CHAT_TEMPLATE | cmp - CONTEXT.json
```

Original synthetic civilian content, CC0-1.0. The manifest records immutable counts and checksums. This package has no training split.
