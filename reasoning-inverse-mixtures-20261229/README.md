# Recovering integer batch sizes from a mixture

This candidate contains **576 Ukrainian and English training rows in 144 worlds**
and **288 held rows in 72 different worlds**. A print shop combines two batches
of cards for training. For evaluation two workshops contribute pieces to a
display, in a different wording family. Batch total sizes and latent problem
IDs are disjoint. In each matched pair a swap of status labels changes which
of two reported marked totals applies while preserving the numeric and word
multisets.

| Case | Paired contrast |
|---|---|
| Different rates, two valid totals | Both answers are unique and the recovered batch sizes differ. |
| Different rates, integer gap | One answer is unique. The other has an algebraic root inside the allowed range but fails integer feasibility. |
| Equal rates | One tally admits multiple allocations, and the other admits none. |

Let A contribute x of n objects and let the two rates be p/12 and q/12.
The marked total k requires p x + q(n − x) = 12 k. Both batch sizes are
positive integers, and the marked count within each batch must be integral.
The builder checks the algebraic result by parsing the visible text
and enumerating integer allocations.

The held integer-gap cell contains 48 infeasible rows. **20** have a whole
number for the algebraic batch size while a per-batch marked count is
fractional. A shortcut that accepts a positive integer batch size without
checking its component counts falsely accepts all 20. Answering both variants
identically cannot complete any of the **144** matched language pairs.

The train file is an opt-in native text-rows-3 candidate. The response is
the exact two-line answer, with a separate worked field for inspecting the
derivation. This release does not include the worked field in the response
token target. Held scoring checks the count, extrema, entire response, matched
pairs and complete bilingual worlds. Pass only the held prompt to the model.

The native Stage C text reader at 512 retained prompt and supervised response
in all 576 rows, with maximum length 209 in its native format. The pinned
Qwen3.5-9B chat test fits all 288 held rows at 512 with 64 reserved. Every pair
has equal chat length. The lexical audit found zero train/held collisions
and zero collisions against 214,675 named prior rows including frozen CE
#242. This qualifies the candidate and a small held diagnostic. Model
learning curves and CE promotion remain open. [Qualification](QUALIFICATION.json) ·
[Manifest](data/MANIFEST.json)

```sh
python -B -m unittest discover -s reasoning-inverse-mixtures-20261229
python -B reasoning-inverse-mixtures-20261229/panel.py build --out /tmp/inverse-mixtures-rebuilt
python -B reasoning-inverse-mixtures-20261229/panel.py score \
  --key reasoning-inverse-mixtures-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions contain id and answer strings. See audit.py --help for the CE
snapshot, its sources and tokenizer.
