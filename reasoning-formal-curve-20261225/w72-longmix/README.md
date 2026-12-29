# w72 long-question mixture

This opt-in bank follows BOARD 10711 and 10743. In #5395, the width-48
leaky specialist's long counting accuracy rose from 80.4% to 89.4%
when the random training window changed from 1–8 to 1–16 rounds at
2,100 updates. The four-times-update control reached 90.6%. This
release changes training examples rather than the specialist. Its
accuracy and compute cost have not been measured.

## Training and held splits

`data/train.jsonl.gz` has 20,000 rows, with the same subject counts as
w72. Within each subject, a deterministic draw retains short w72 rows
and replaces the rest with longer examples. All 5,000 replacements
are also in `train-long.jsonl.gz` for auditing. The original dev,
digits, held_all, long, other, shown and words files are byte copies.

| Subject | New training rows | Training statements | New held worlds | Held statements |
| --- | ---: | ---: | ---: | ---: |
| Counts | 1,666 | 11–16 | 126 | 18–24 |
| Forward chance | 1,667 | 9 or 11 | 126 | 13 |
| Logic | 1,667 | 15–17 | 126 | 18–22 |

For counts, the two starting balances are followed by 9–14 training
updates or 16–22 held updates. Every update changes the balance asked
about. The first-eight-update shortcut, the starting balance and the
last update number are screened out. Forward chances have 4 or 5
transitions in training and 6 held. Each transition has two condition
records, so only odd statement counts occur. Logic has planted chains
of 10–12 rules in training and 13–17 held, with balanced true, false
and unknown labels. Unknown chains have an unmet guard. Statements,
updates, proof rules and the model's internal training rounds are
different quantities.

`long2.jsonl.gz` is the English held key in the same formal wire
format. The two input files contain only IDs and prompts, and the
Ukrainian key is separate. Its 378 prompts are translations of the
same held worlds. The historical w72 evaluation remains available.
The fresh examples supply formal records and answer labels for the
specialist. Native Ukrainian B2 reader qualification is outside this
release.

## Verification

A chronological ledger and an independent signed-sum oracle agree on
counts. Rational recurrence and joint-state enumeration agree on
chances. CNF checks logic. The native C++23 engine and B2 pointer
layout accept all 5,378 fresh English rows. New English training rows
fit 512 tokens. All bilingual held prompts fit 1,024 with 64 reply
tokens reserved; maxima are 422 English and 731 Ukrainian. The
release has no duplicate new prompts or exact prompt collisions with
the named frozen w72 files. Four tests include deterministic rebuild,
unchanged split pins, per-subject row budgets and the cutoff controls.

For an equal-row specialist comparison, use original w72 against
this mix while holding the runtime round schedule and optimizer
fixed. Report the default short and long controls beside long2.
Row counts are matched. Sequence lengths and token budgets differ.

```sh
python -B build.py --out /tmp/w72-longmix-rebuild
python -B -m unittest -v
python -B score_long.py --predictions raw-replies.jsonl
```

The scorer expects whole literal replies from both input files,
joined by ID. It reports results by length, subject and language,
with bilingual both-right outcomes and the counting prefix shortcut.
For stage A/B2 catalog checks, use the formal English rows. Run
`qualify.py --tokenizer … --template …` to emit the native fixtures
for the existing w72-tollens checker.

[Manifest and SHA-256 pins](data/MANIFEST.json) ·
[Native and context qualification](data/QUALIFICATION.json)
