# Conditional direction and complementary readings

An English–Ukrainian companion to the BOARD 7914 request for fresh conditional
role reversals, complementary states and negative existential questions.
Each sample has two binary readings. A single directed rule applies separately
to each sample. The log rules out the queried reading for two samples and
leaves the third sample's queried reading open. Evidence at the other mark
can settle the answer by direct application or contraposition. Under the
opposite rule direction, the evidence can leave either reading possible.

| Split | Worlds | Rows | True | False | Unknown |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 36 | 576 | 144 | 144 | 288 |
| Held | 18 | 288 | 72 | 72 | 144 |

Each world crosses rule direction, the observed reading at the complementary
mark, and existential versus negative existential questions in both languages.
The true and false classes are symmetric. The paired design intentionally
leaves half the rows unknown. Train responses give a label and a short
justification. The splits use distinct sample and mark IDs, seeds, settings,
and surface forms. [Manifest and hashes](data/MANIFEST.json)

All 144 held direction pairs preserve the word and punctuation multiset, query,
and exact raw Qwen token length while flipping the verdict. Reversing only the
observed state also flips all 144 matched verdicts. Applying both edits
preserves 72 unknown pairs and flips 72 decisive pairs. The explicit
completion enumerator parses each rendered log and checks the separate
case-based oracle. The shortcut that interprets the implication as a
biconditional scores **144/288**, with **0/144** direction pairs correct and
**0/18** complete worlds. [Shortcut report](SHORTCUT.json)

The CPU check retained all training supervision at 512. Held chat maxima
are 224 EN and 293 UK, including a 64-token generation allowance. The
[qualification](QUALIFICATION.json) detects zero exact or near collisions
under the pinned pilot screen. It compares the new held data against 257,683
prior rows and the new train data against 91,527 protected rows, including
the exact shared w24g-f and w24g-o4 held file. Keep only the
`prompt` field in the evaluation request and the public scoring key outside CE.
The fourth writer and its evaluation are unchanged.

## Direction pair index

The [v1 pair index](data/held-direction-pairs.json) pins both frozen #278
sources and lists 144 explicit pair IDs, each with `language`, `group_id`,
`forward_id` and `reverse_id`. The two member fields join to the held-input row
`id`. Each held row appears exactly once, with 72 pairs per language. This
index contains no labels or answers. Follow the fixed, label-independent
`evaluation_order`, using the same order for every arm. Send only prompt text
and reset state between rows. Keep IDs at the reader for joining predictions to
`held-key.jsonl.gz`. Original ID suffixes and file positions encode the design
cells and deterministically predict the verdict. A pair is correct when both
members are correct. Use the world as the resampling unit for uncertainty.
The last command below rebuilds the index.

This synthetic control covers a single directed rule over a complete finite
sample list. It measures use of direction and scope. It does not establish
deep proof performance or gains in model training. The held artifact was
frozen using only the CPU oracles and static checks.

```sh
python -B reasoning-conditional-direction-20261228/build.py
python -B -m unittest discover -s reasoning-conditional-direction-20261228
python -B reasoning-conditional-direction-20261228/score.py \
  --key reasoning-conditional-direction-20261228/data/held-key.jsonl.gz --converse-shortcut
python -B reasoning-conditional-direction-20261228/pair_index.py
```

For evaluator output, replace `--converse-shortcut` with `--predictions FILE`.
Each JSONL row contains `id` and `answer` with the label on the first
nonempty line. Reproduce the qualification with `qualify.py`, the pinned
[#242 inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md) and
[#261 chat template](../reasoning-alias-slot-control-20261228/README.md).
