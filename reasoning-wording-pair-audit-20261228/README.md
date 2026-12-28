# Formal wording comparison audit

An offline audit for the comparison correction in BOARD 7806. Join by source split, seed and index, then verify the formal problem, ordered statements, question, subject and answer before comparing rendered prompts. Source indices repeat across the three splits of the fourth-writer bank.

| Frozen comparison | Same formal problems | Byte-identical full prompts | Locally identical statements | Identical prefixes through statement end |
| --- | ---: | ---: | ---: | ---: |
| formal-v1 words vs curve words | 256 | 0 | 265 / 1,741 | 47 / 1,741 |
| Fourth writer, w24g-o4 vs w72 | 768 | 768 | 6,681 / 6,681 | 6,681 / 6,681 |

[Default versus curve](DEFAULT-VS-CURVE.json) confirms the 265 locally identical statements. Only 47 also share the entire preceding text through the statement end. Local equality alone does not hold the surrounding prompt constant. Exactly 41 question surfaces match in that comparison. The [fourth-writer files](FOURTH-WRITER.json) share one compressed hash. Reports give support counts by formal slot and subject. Locally identical statements are compared after trimming only surrounding space. Prefix and full-prompt equality are byte-for-byte.

```sh
python -B -m unittest -v
python -B audit.py --left "$FORMAL_V1_WORDS" --right "$W24G_WORDS" | cmp - DEFAULT-VS-CURVE.json
python -B audit.py --left "$W24G_O4_OTHER" --right "$W72_OTHER" | cmp - FOURTH-WRITER.json
```

Inputs are [formal-v1 words](../reasoning-formal-20261222/data/words.jsonl.gz), [w24g words](../reasoning-formal-curve-20261225/w24g/words.jsonl.gz), [w24g-o4 other](../reasoning-formal-curve-20261225/w24g-o4/other.jsonl.gz), and [w72 other](../reasoning-formal-curve-20261225/w72/other.jsonl.gz).

To audit correctness, pass both `--left-receipt` and `--right-receipt`. Each normalized receipt is a JSON object with the compressed `bank_sha256` and `rows` keyed by `split`, `seed`, and `index`. Each row also contains a Boolean `statement_correct` array in source order and a Boolean `problem_correct`. The audit checks complete coverage and the bank binding. It reports separate exact-prefix, local-only and changed-statement outcomes, and separates whole-problem outcomes by exact prompt identity. The receipt producer supplies correctness using the same contract on both runs. No original model outcomes are bundled. Treat the problem as the comparison unit for uncertainty estimates because statements share context.
