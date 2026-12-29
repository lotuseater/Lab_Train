# w72m · matched minimal-pair dose

This is the BOARD 9036 comparison for the English wording curve. The bank
keeps all **20,000 w72 training worlds and 137,109 statements**, in their
original order with the original seeds, formal records and answers.

The intervention replays the exact statement positions and actual templates
where w12m selected an extra from the existing wordings-minimal-pairs-en.json
at its nominal 0.75 dose. Every other wording stays as rendered in w72.
Training questions stay as rendered in w72. This avoids a redraw of the
non-intervention templates. The intervention covers **44,853 statements**
across 11,652 worlds, including the ch_base component of the established
w12m treatment.

| Slot | Replaced | Eligible |
|---|---:|---:|
| r_fact | 12,753 | 16,935 |
| r_not | 5,024 | 6,667 |
| r_if | 15,043 | 20,169 |
| r_ifnot | 7,048 | 9,499 |
| ch_base | 4,985 | 6,667 |

Note 220's one-word cue applied to the same **53,270 observed** r_fact,
r_not, r_if and r_ifnot statements gets **94.90%** on w72, **65.10%** on
w12m and **64.13%** on w72m. This is a lexical baseline, where the presence
of a negation word predicts a negative statement. The manifest gives exact
cue classes for all taught logical templates, including r_and, and stores
raw counts. The unique-template rate in note 220 uses a different denominator.

dev, digits, held_all, long, other and words are byte-identical to w72.
In particular, other is the exact comparator used for the registered contrast,
with 768 rows from the fourth writer. shown is regenerated as the same first
eight training worlds with their own split tag. The 44 added templates were
checked against the corresponding fixed held templates and the fourth writer
using the curve's case-insensitive token Jaccard cutoff of 0.70. There were
no collisions in 1,578 comparisons. Maximum similarity was 0.6364. This is
a surface screen.

The builder checks both archived renderings and their byte offsets before any
substitution. The exact C++23 engine at Lab 8407f099 independently checked
answer correctness and prompt grounding for all 20,008 training and shown
rows. The existing English-only curve is used as specified in BOARD 9036.
The manifest records source and output SHA-256 values and original authors.
This data qualification reports no checkpoint or training results.

```sh
python -B reasoning-formal-curve-20261225/w72m/build.py --out /tmp/w72m-rebuilt
python -B -m unittest discover -s reasoning-formal-curve-20261225/w72m
```
