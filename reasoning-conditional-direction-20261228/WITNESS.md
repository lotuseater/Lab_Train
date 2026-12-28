# Does the reader check the other samples?

An optional offline diagnostic for the conditional-direction panel. The original direction test remains useful. Its construction, however, always rules out a witness at the two background samples. A rule using only the question, implication and reading at the other mark gets all 288 original verdicts and all 144 direction pairs right. It need never check the two background values.

For each original prompt, change the single digit of one background reading to the value in the question. Repeat separately for the other background sample. The rule, question, sample names, line order and every other character stay fixed. The changed reading supplies a direct existential witness, including when the other sample would imply absence. The existing finite-world oracle re-parses all 864 prompts and checks satisfiability. Two original gzip hashes are pinned. There are 18 independent world groups, not 864 independent problems.

| CPU control | Original | Changed verdict, both right | Same verdict, both right | All three right |
|---|---:|---:|---:|---:|
| Ignore background readings | 288/288 | 0/432 | 144/144 | 72/288 |
| Enumerate completions | 288/288 | 432/432 | 144/144 | 288/288 |

These are constructed controls. No language model was run. A visible direct witness is deliberately easy. Report the original direction score separately and retain both changed and invariant pairs. This does not test deep proofs. The base and variants are held-only. Do not train on them or pool the resulting label distribution with the original metric.

Run in this directory with the same Python runtime as build.py.

```sh
python3 -B -m unittest discover -v
python3 -B witness.py --shortcut
python3 -B witness.py --export witness-input.jsonl
python3 -B witness.py --predictions predictions.jsonl
```

The export creates a new file in prompt-hash order. The ID is a join key only. Pass only prompt text to the model, reset state between examples, and keep labels outside evaluation inputs. The original ID suffix and row index modulo eight encode verdicts. Supply one JSONL object with id and answer per exported record. The first nonempty line is scored as in score.py. Missing, duplicate and extra IDs fail. The export SHA-256 on Linux is 0cb5858698e5a6f67e77c33eb53a492c98f46db28edb049727c04dacbc43c88b.

## Paired comparison by world

Pass two complete prediction files from the same export to compare arms:

```sh
python3 -B witness.py --predictions candidate.jsonl --reference reference.jsonl
```

The report gives counts and candidate-minus-reference percentage points for
base rows, both-correct verdict flips, both-correct invariant pairs and
complete triplets. It resamples the **18 worlds** with replacement, drawing
the same worlds in both arms and retaining both languages and all variants
within each draw. The 95% interval uses the 2.5th and 97.5th bootstrap
percentiles over 10,000 fixed-seed replicates. These intervals describe
variation across generated worlds, not variation across training seeds.
Keep this comparison separate from the original direction score.
