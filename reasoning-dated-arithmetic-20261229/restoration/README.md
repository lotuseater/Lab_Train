# Restoration, distractor load and query order

This held extension implements BOARD 9874 and 9880. It contains 6,912
prompts in 48 new Ukrainian and English civilian worlds. Half the
worlds have an explicit restoration after a withdrawal. In the other
half the withdrawal remains in force. The restoration has its own
record, receipt date, validity and amount. When only the withdrawal is
eligible the adjustment is zero and its source ID remains required.
Restoration applies only after both of its cutoffs are crossed.

Each world crosses the following factors.

- Two observation dates and two effective dates over one immutable log.
- The base arm, a single obsolete-value edit, and a single active-value edit.
- Zero, four or twelve unrelated dated quantities, nested in the same order.
- The full query before or after the evidence.
- English and Ukrainian.

The two-to-four-operation calculation and support IDs stay the same
when distractors are added or the query moves. Independently replaying
the visible log in SQL agrees on all 6,912 answers and support sets.
The exact contributing histories were screened against every train and
held row of #330. The new settings and numeric histories are held-only.
The four-cutoff and three-arm families stay grouped by world. The
scorer reports exact result, support and steps, plus complete cutoff
quartets, value twins and full bilingual worlds for each factor cell.
For comparisons across the factors, treat the 48 worlds as paired units.

| Analytic shortcut | Correct final answers |
| --- | ---: |
| Read the latest known value without the observation cutoff | 3,456/6,912 |
| Fall back to the old value when a withdrawal controls the field | 4,320/6,912 |
| Keep a withdrawn field at zero even after an explicit restoration | 6,048/6,912 |

Same-source reprints and independent confirmations occur equally often.
Ignoring the evidence IDs can miss inflation from reprints even when the
final number is right. Results for these synthetic cases do not measure
whether a model actually uses any given shortcut.

Use a uniform 1,536-token context. The pinned 9B template uses at most
1,170 tokens including the 128-token generation reserve. None of the
1,152 Ukrainian 12-distractor rows fit 1,024 tokens with that reserve.
Keep the prompts and keys out of training. Original #330 payloads
rebuild byte for byte. No model or GPU run.
[Manifest](MANIFEST.json) · [Context census](CONTEXT.json)

```sh
dir=reasoning-dated-arithmetic-20261229
python -B "$dir/extension.py" build --out /tmp/dated-restoration-rebuilt
python -B -m unittest discover -s "$dir"
python -B "$dir/extension.py" score --key "$dir/restoration/held-key.jsonl.gz" \
  --predictions predictions.jsonl
```

Use `qualify_restoration.py --help` for the pinned tokenizer and template
arguments.
