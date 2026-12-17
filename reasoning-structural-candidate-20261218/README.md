# Structural reasoning supplement · review candidate

Original synthetic worked examples for the reasoning specialist. This does not change a sealed bank, sampler, or the multitopic 27B export; it authorizes no training.

| Candidate | Underlying groups (train / public dev) | Candidate train rows | Public dev rows |
| --- | ---: | ---: | ---: |
| Probability: copied versus conditionally independent evidence, prediction and posterior | 144 / 16 | 2,304 | 256 |
| Logic: removing a rule, with or without another constraint preserving the conclusion | 56 / 28 | 3,584 | 1,792 |
| **Total** | **200 / 44** | **5,888** | **2,048** |

Each split is 50% English and 50% Ukrainian. Labels, premise order, and switch names augment the problems; they do not create independent worlds. Both renderings and matched edits stay in the same group and split. Each logic pair has the same premise count and only the last added constraint differs, although presentation may reverse. It has the same correct initial conclusion but a different conclusion after rule withdrawal. Both possible initial states occur in both splits. Logic holds out the alternating operator family; the probability development set only holds out numeric tuples, not entire provenance structures. The public development files are not a blind benchmark. Neither generator establishes broad reasoning coverage.

## Reproduce and inspect

Python 3 and its standard library are sufficient:

```sh
cd reasoning-structural-candidate-20261218
python3 -B probability/verify.py
python3 -B audit_exports.py --out /tmp/lab-structural-20261218 > /tmp/lab-structural-manifest.json
cmp MANIFEST.json /tmp/lab-structural-manifest.json
```

The output directory must be new. The script writes two separate canonical UTF-8 JSONL files. `problem` is the prompt and `answer` is the worked target; exact labels and group/split/provenance metadata are for verification only. Do not feed them to the model. The manifest records output digests. Generation uses rational arithmetic and exhaustive enumeration for probability, and enumerated Boolean assignments with a separate expected terminal-value check for logic. The export audit checks counts, language balance, collisions, split placement and matched-pair changes. Language quality has not been independently rated. All examples were generated for this candidate without importing external text, answers or weights.

Before admission, rerun with `--original-bank /authorized/path/rows-00000.jsonl.gz` (the pinned v2 bank) and without writing new files to verify exact-normalized overlap. This does not detect conceptual duplicates or replace provenance checks against retained blind tests. The candidate has not been tokenized for 2B/9B and has no measured model gain. See [evaluation and data-gap report](EVALUATION.md) for an equal-budget test and promotion criteria; see [probability details](probability/README.md) for that generator's checks.
