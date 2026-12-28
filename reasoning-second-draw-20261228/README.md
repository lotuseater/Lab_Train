# The second draw after an observed first draw

Fixed bilingual held diagnostic for sequential sampling. A box contains
tickets with a stripe, a dot, both or neither. An observation concerns the
first ticket and the question asks about the second ticket. Two named
procedures are visible. They differ on whether the first ticket is returned.
Swapping their names changes which procedure applies to the query. The
population, report order, selection and question stay fixed. Each pair has
the same word, number and punctuation multisets.

The test contains **1,152 prompts in 144 worlds**, crossing language, the
direction of conditioning and replacement. Let N count all tickets, A
count tickets with the first observed mark, B count tickets with the
queried mark and J count tickets with both. With replacement the answer
is B/N. Without replacement it is (AB − J)/(A(N − 1)). This subtracts
exactly the ordered pairs that would reuse the same ticket. The generator
also reparses every prompt and enumerates eligible ordered ticket pairs.
The two oracles agree on every row. The sampled associations produce
both increases and decreases when the ticket is kept out.

Always assuming replacement gets **576/1,152**. Answering the one-ticket
conditional J/A gets **0/1,152**. Neither shortcut gets a complete matched
pair. The scorer separately reports mathematically exact fractions and
correct reduced form, both members correct, prediction changes and
complete bilingual worlds. Treat the world as the uncertainty cluster.
Send only the prompt to the model and keep the key outside training.
No model result informed row selection.

All 576 matched pairs have identical token lengths under the pinned Qwen
chat template. Every row fits 512 tokens with a 64-token generation reserve.
The maxima with reserve are 207 EN and 262 UK. The pilot overlap screen
found zero collisions across 209,763 named prior rows, including the
frozen #242 CE file. [Qualification](QUALIFICATION.json)

This is a held-only diagnostic over exact finite draws. It complements
the scope and denominator tests in [#246](../reasoning-conditional-joint-20261228/README.md).
It makes no claim about complex sampling or the quality of chain-of-thought.

```sh
python -B reasoning-second-draw-20261228/build.py
python -B -m unittest discover -s reasoning-second-draw-20261228
python -B reasoning-second-draw-20261228/score.py \
  --key reasoning-second-draw-20261228/data/held-key.jsonl.gz --shortcut always_replace
```

Replace the shortcut option with --predictions FILE for JSONL predictions
with id and answer. [Provenance and exact hashes](data/MANIFEST.json)
