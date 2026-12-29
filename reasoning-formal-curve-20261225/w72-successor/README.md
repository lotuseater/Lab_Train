# w72 wording successor

This English candidate addresses Lab board 9834 and 9835. It retains the
20,000 formal worlds of w72 train and rewrites selected statement surfaces.
An optional second training view shares `pair_id` with 480 rows in
`train.jsonl.gz`, with 160 worlds per subject. Use the join to measure
agreement on the same records or opt into paired supervision. The baseline
training row count remains 20,000.

| Intervention | Realized coverage |
| --- | --- |
| Positive logic with negation cues | Eight train families, four new forms per family per slot for `r_if` and `r_fact` |
| Count transfers | Six giver-fronted forms, applied to 3,829 statements |
| Conditional chances | Four forms each for state-first, condition-last, and declared conditional-row frames, applied to 10,553 statements |
| Held transfer | 768 rows with 166 logic, 119 counts, and 66 chance statement template IDs |
| Paired train | 480 rewritten mates, with identical formal records, labels, and worlds |

The train contains 7,109 of 56,871 logic statements with two or more
lexical negation cues (12.50%). This uses the word list in
`polarity_cue_report` at the qualification revision and counts all five
logic statement slots. Negative statement bytes and positions are
unchanged, including the 184 with two or more such cues. The authored
forms are in [forms.txt](forms.txt). The highest token-set Jaccard
similarity of a new train form to a checked same-slot held form is .619,
below the historical .70 threshold.

`held_transfer.jsonl.gz` uses the same held worlds as fourth-writer
`other`, with no exact formal-record intersection with train and new held-only logic constructions for hypothetical
contradiction and complement exclusion, plus fresh probability-mass
forms. All forms in both authored logic families are kept out of
successor training and its paired view. The previously published
`held_all` and `other` remain byte-identical historical controls.
For holdout inference, group by construction and retain each template
identity inside it. In each of the three new views, the
`template_family_ids` and `statement_template_ids` arrays align with
`statement_ends`. New IDs identify authored construction families.
Legacy IDs retain their source and slot and use broad syntactic
clusters such as antecedent-first and recorded forms. Report conclusions
for the two held-only logic families separately, since two families give
limited evidence for transfer to arbitrary forms.

The pinned C++23 formal engine and B2 layout, field-pointer and token
mapping routines qualified all 21,248 new-view rows. The largest raw
contexts were 208 for train, 197 for train pairs and 323 for held
transfer with the pinned 9B tokenizer. The runner still needs to
register the new bank and held split before evaluation. No model or
GPU run has read these files.
[Exact file pins and census](data/WORDINGS.json) · [Context qualification](QUALIFICATION.json)

```sh
folder=reasoning-formal-curve-20261225/w72-successor
python -B "$folder/build.py" --out /tmp/w72-successor-rebuilt
python -B -m unittest discover -s "$folder"
```

For the native check, compile `native_check.cpp` with C++23 against the
pinned Lab revision's `tools/lab-nn/include` and
`tools/lab-nn/src/reasoning/formal_engine.cpp`. Pipe
`qualify.py --tokenizer /path/to/tokenizer.json` into that executable.
