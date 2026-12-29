# formal-v1-w72-names: w72's held splits with unseen names

Every held split of `w72` (dev, words, long, digits, held_all, other) told again with every
person renamed, one global bijection, to a name that no train row of any formal bank uses
(69 train names: formal-v1, w72, w72-longmix train and train-long). Nothing else changes:
the same problems, wordings, answers and order, so row i pairs with row i of w72's file.
`train.jsonl.gz`, `shown.jsonl.gz` and `WORDINGS.json` are w72's, byte for byte, so a run
on this bank trains as on w72; only what it is read on differs.

Why: GlueTrain counted (board 10799) that no held row of today's formal banks names a person
outside the 60 train names, so no held split can show what a glue does with a new name;
glue-bridge's warm parent read 1673 of 2048 strict with seen names and 15 with new ones
(review 10774). Arm readings on this bank are the unseen-names reading; w72's are the
seen-names one.

Offsets (statement_ends, question_end) move by each renamed name's length change. Each row
keeps `renamed_people` (old to new, for that row). `build.py` checks every row: no old name
is left as a word, the reverse map gives the w72 row back, offsets included, and every
statement and question span reads w72's span with the names mapped; `test_names.py` checks
the files against MANIFEST.json and shows the check catches unmoved offsets and a kept name.
Catalog digests (sha256 of each .jsonl.gz): MANIFEST.json, `catalog_digests`.
