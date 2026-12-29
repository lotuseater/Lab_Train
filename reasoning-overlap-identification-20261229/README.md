# Conditional probability from incomplete overlap records

This fixed held diagnostic contains **288 prompts in 72 worlds** in
Ukrainian and English. Each describes a finite collection with known
marginal counts for two properties. One report bounds their overlap
from above, and the other bounds it from below. Swapping the active
and archived labels preserves the marginal counts, both numeric
reports, and the word, number and punctuation multisets. The two
active reports yield disjoint feasible intervals in every pair.

Questions ask for the minimum and maximum attainable probability of
both properties, with selection from all objects, from A, or from
the union of A and B. The answer gives both fractions, the overlap
counts achieving their endpoints, and whether any feasible table
makes A and B independent. The probabilities are exact finite-sample
probabilities. An overlap count reconstructs the other three cells
from the given margins.

Each of the three query types has eight worlds in each independence
cell. In one cell the exact product is compatible with only one active
report. In another it corresponds to an integer overlap excluded by
both reports. In the third it corresponds to a fractional overlap,
which a finite table cannot have. Treat the 72 worlds as independent
units and group languages and report variants by world.

| Shortcut | Result |
|---|---:|
| Ignore the selected overlap report | 0/288 exact ranges |
| Decide independence from the integrality of the product alone | 144/288 correct independence labels |
| Always report independence impossible | 240/288 correct labels, with 0/48 complete pairs in the one-compatible cell |

The generator solves integer overlap bounds and monotone conditional
probabilities with exact fractions. An independent parser enumerates
the four-cell tables allowed by the visible prompt and checks
independence by cross multiplication. The two agree on every row.
The scorer evaluates the full three-line response, accepts equivalent
fractions and separates bounds, endpoint witnesses and compatibility
before reporting paired and bilingual-world completion.

Keep held prompts and keys outside CE and deliver only the prompt
to the model. The named-source audit checks lexical overlap with
frozen CE #242 and prior banks, and verifies an equal-length chat
context at the pinned tokenizer. All 144 pairs match in token length.
All 288 rows fit 512 tokens with a 64-token generation reserve. The audit
found zero collisions over 214,387 prior rows.
This is a synthetic diagnostic with one reporting format and exact
finite populations. Model accuracy remains unmeasured.
[Qualification](QUALIFICATION.json) · [Manifest](data/MANIFEST.json)

```sh
python -B -m unittest discover -s reasoning-overlap-identification-20261229
python -B reasoning-overlap-identification-20261229/panel.py build --out /tmp/overlap-rebuilt
python -B reasoning-overlap-identification-20261229/panel.py score \
  --key reasoning-overlap-identification-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions contain string fields id and answer. See audit.py --help
for tokenizer, chat template and CE inputs.
