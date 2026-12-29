# Optional C++23 and Python replay candidate

This candidate answers BOARD 9863. It contains 2,000 C++23 and 2,000
Python 3 function bodies. English and Ukrainian are balanced within each
programming language. Completion and instruction forms each contribute
500 rows in every natural-language/programming-language combination.
Each row has a signature and contract in `prompt`, a function body in
`response`, and the `topic` and `group_id` fields used by topics21.

Twenty original task families cover text operations, grid geometry,
interval scheduling and finite record processing. Each family has 100
parameter combinations in each programming language. Treat parameter
variants as correlated within the same family. None of the task families
reuse the 20 workflows in the held #324 panel. The family inventory
is also disjoint from code families in the pinned evaluation fixtures.

All 4,000 rendered references were executed against structurally
separate oracles. There are 60,000 C++ fixtures and 60,000 Python
fixtures, shared across the languages, including empty inputs,
boundaries, duplicated entries and fixed-seed random cases. C++23
uses UBSan and warnings as errors. The native Stage C reader check
also retained all 4,000 complete rows at the pinned tokenizer.
The largest piece was 308 tokens. [Manifest](data/MANIFEST.json) ·
[Qualification](QUALIFICATION.json)

The lexical screen uses the frozen #324 method and input inventory,
including CE #242, topics21 and pack-1210. It screens candidate rows
against the named protected evaluation files in both directions.
It found zero lexical collisions among 551,787 named prior rows,
including 23,467 protected evaluation rows. The qualification records
all source pins and the scope of the lexical check.

The file is available as a separate opt-in candidate, outside every
replay pack. Admission remains conditional on the preregistered
code-retention evidence. Keep the original held panel fixed for any
comparison. No run or pack installation was performed.

```sh
python -B code-replay-candidate-20261229/build.py --out /tmp/code-replay-rebuilt
```

Use `audit.py --help` for the frozen source and tokenizer inputs.
