# Comparing overall rates and equally weighted rates

This fixed held panel contains **384 prompts in 96 worlds** across Ukrainian
and English. A short report presents two categories of observations from
each of two sources. It asks for both sources' overall success rates, then
for their success rates when the two categories each get half the weight.
The response also names the winner or identifies a tie under each comparison.

In each world, one matched version swaps the two category sample sizes within
each source. All four category rates, the total observations for each source
and each category, and the wording stay fixed. In 72 worlds, the overall winner flips between the two versions. These
worlds are balanced over the three equally weighted outcomes, with 24 worlds
for each. In 24 additional control worlds, both comparisons have the same
winner across the two versions, with 12 worlds favoring each side. Each of
four civilian settings occurs in every cell. The equally weighted rates
stay fixed across the pair in both cases.

Twelve of the flip worlds have strict same-direction differences in both
categories and an overall reversal in one version. A shortcut that picks
the side with more observations in the easier category gets the overall
winner in **288/288 flip rows** and **48/96 stable rows**, or **0/48 complete
stable pairs**. Using the overall winner for the equally weighted question
scores **192/384**, including **0/96** in the true-tie stratum.
For an evaluation,
keep both languages and arms together and count each world once.

The builder compares an exact rational calculation on the latent rates against
a separate calculation that parses the visible counts, reconstructs each
source's rates and compares the two winners. The scorer checks the entire
three-line response, accepts equivalent fractions and rejects appended text.
Report each field, complete responses, paired complete responses by language
and bilingual worlds. This is a structured generation diagnostic for descriptive
rates. It has no model baseline or causal inference claim.

Send only the prompt to the model. Keep the held key outside training. The
qualification audit pins the named CE and prior sources, checks lexical overlap
with the frozen #242 method, and measures full chats using the pinned 9B
tokenizer and thinking-disabled template. The audit covers measured lexical overlap
and this tokenizer configuration. Zero collisions appeared across 211,987 named prior rows. All 192 pairs have equal chat token lengths. Context maxima including the 64-token response reserve are 243 EN and 370 UK. [Qualification](QUALIFICATION.json) ·
[Manifest](data/MANIFEST.json)

```sh
python -B -m unittest discover -s reasoning-weighted-rates-20261229
python -B reasoning-weighted-rates-20261229/panel.py build --out /tmp/weighted-rates-rebuilt
python -B reasoning-weighted-rates-20261229/panel.py score \
  --key reasoning-weighted-rates-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions contain one `id` and one complete raw `answer` string per JSONL
row. See `audit.py --help` for the pinned audit inputs.
