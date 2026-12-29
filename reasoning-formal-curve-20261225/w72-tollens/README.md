# w72 modus tollens and affirmed-consequent twins

This opt-in English bank answers BOARD 9974. It applies the #5051
enumeration to pinned w72 train and held_all logic worlds. An added
denial of a reachable consequence makes the asked antecedent false.
An otherwise identical record affirms the consequence. That twin
must allow both truth values for the antecedent. Existing per-split
w72 `r_not`, `r_fact` and `q_logic` templates render the probe and
question. The w72 source payloads are immutable.

The independent CNF verifier reproduces the #5051 negative-candidate
census of 8,108 train and 327 held. Of those, 2,237 train and 87 held
affirmed twins are inconsistent. The native engine can return
`unknown` for an inconsistent closure when the asked trait itself
is unsettled. This bank requires a satisfying model for both truth
values and excludes such pairs from train and held.

| Split | Rows | Pairs or controls |
| --- | ---: | --- |
| Candidate train | 11,742 | 5,871 sign pairs |
| Held sign panel | 480 | 240 sign pairs |
| Held path-break extension | 97 | 97 controls matched to retained denied rows |

A `depth` of one through five counts the single-premise positive
rules on the selected reachable path. It is a witness length rather
than a global minimum over indirect conjunctive proofs.

The held path controls swap the consequents of two rules while
keeping their antecedents, the question and the appended denial.
The paired prompts have identical word and punctuation multisets
and pinned chat token lengths. Under the rewritten rules the antecedent
is genuinely unknown. A shortcut that reads only the sign of the
appended fact can complete all 240 sign pairs and zero of these 97
path pairs. Score both diagnostics separately by `group_id`, and
keep `world_id` intact for any resampling.

The pinned native formal engine and B2 pointer-layout routines
agree on all 12,319 rows. Full pinned 9B chats fit 512 with 64 tokens
reserved for held answers. The longest held context with reserve
has 268 tokens. Keep keys and explanations on the scoring side.
Registration in a live runner is separate. No model or GPU run.
[Manifest](data/MANIFEST.json) · [Qualification](QUALIFICATION.json)

```sh
dir=reasoning-formal-curve-20261225/w72-tollens
python -B -m unittest discover -s "$dir"
python -B "$dir/build.py" build --out /tmp/w72-tollens-rebuilt
python -B "$dir/build.py" score --key "$dir/data/held-key.jsonl.gz" \
  --path-key "$dir/data/path-control-key.jsonl.gz" --predictions predictions.jsonl
```

To repeat the native qualification, compile `native_check.cpp` with
C++23 and the pinned Lab `formal_engine.cpp` and include directory.
Pipe `qualify.py --tokenizer ... --template ...` into the checker.

[The held person-binding companion](binding/README.md) uses conjunctive
rules and independently swaps the supporting and denying fact owners
across 100 matched quartets.

## Catalog layout

`data/` contains `train.jsonl.gz`, `dev.jsonl.gz`,
`held_tollens.jsonl.gz` and `held_tollens_path.jsonl.gz`.
The held files are byte copies of the original answer keys. The dev file
has 1,302 train-format rows in 651 complete denial/affirmation pairs
from 246 newly drawn worlds. Depths 1–5 are represented, with 1,050
rows at depth 1 and 2 at depth 5. The generator checks source-world,
row and formal-record separation from the released files.

Use `python -B build.py catalog --out /tmp/w72-tollens-catalog` to
reproduce the catalog layout. The shared pinned input is
`../catalog-dev-source.jsonl.gz`. Its generator takes the Lab
`tools/lab-jobs/kinds/glue-net/code` directory at
`8407f0997ff0b9c029e73f95423d93cc3bd92cae` via `--code`.
`qualify.py --dev` emits the native dev fixtures and checks chat length.
[Catalog SHA-256 pins](data/CATALOG.json) ·
[Dev qualification](data/CATALOG-QUALIFICATION.json)
