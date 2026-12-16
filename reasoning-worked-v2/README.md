# reasoning-worked-v2 (16 Dec 2026)

Worked reasoning solutions for training the specialist alone: 34,696 training rows, 2.30 million answer tokens (Qwen3.5 tokenizer).

It replaces `reasoning-worked-1216`, where one program gave about 72% of the training answer tokens and the sources behind 94% of them had no
held-out row. Here the largest source gives 30%, and every training source has held-out rows.

| Source | Training rows | Licence |
|---|---|---|
| FLDx2 (hitachi-nlp/FLDx2), formal deduction | 8,278 | CC-BY-4.0 |
| GSM8K (openai/gsm8k, train split), written by people | 7,341 | MIT |
| AQuA-RAT (deepmind/aqua_rat, train split), written by people, filtered | 7,000 | Apache-2.0 |
| Spatial worked solutions, Lab program | 4,515 | Lab |
| Bayes worked solutions, Lab program | 2,500 | Lab |
| Multitopic mathematics, Lab-run Codex generator | 2,007 | Lab |
| Tariff worked solutions, Lab program | 1,989 | Lab |
| Other Lab programs | 1,066 | Lab |

`split` in each row:

- `train`
- `dev-select`: 800 rows of the training sources in problem groups that training never sees, and 400 rows of problem families absent from training
- `dev-unseen`: 413 more rows of those absent families

No prompt and no problem group is on both the training and a held-out side. Do not train on the two `dev` splits.

`rows-00000.jsonl.gz` holds all rows; the sha256 of the unpacked file is in `MANIFEST.json`. `ids-*/MANIFEST.json` are the receipts of the token-id
files made from it with `bank_ids.py`, one per tokenizer. The builder is `results/mixed-topic-27b/reasoning-worked-1216/tools/worked_v2.py` in
the Lab repository. AQuA-RAT rows pass a filter on format, plain arithmetic and the final number; some wrong or untidy solutions remain.
