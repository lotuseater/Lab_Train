# Reader retention under changes in entity names

This is a controlled replacement for the small CPU bank from Lab_Train #395.
The first 72 training rows and the 24 original development rows are pinned
by byte digest in prepare.py. Each arm replaces the 24 logic examples only.
Do not concatenate the arms or feed the evaluation files into training.

Run `python3 prepare.py /tmp/reader-banks` from this directory (Python 3.10+).
The script checks the saved snapshots, rewrites statement and question ends,
and emits an independent set of Native train/dev/words/long gzip inputs per
arm. Use a clean output path. Use `--write` only to regenerate the snapshots.
The original one3 logic examples remain in the sibling directory. Each of
the other four train snapshots has 24 rows in source order.

| Arm | Second person in the negative fact |
|---|---|
| one3 | Sue |
| one4 | Suzy |
| many3 | Sue, Uma, Ivo, Roy |
| many4 | Suzy, Ulla, Ivar, Rory |
| mixed | Sue, Ulla, Ivo, Rory |

Each person occurs equally often with each of the three labels. Names in
the question change consistently. The first person, predicates, labels,
counts and chance examples and their order stay fixed. Short and long names
also differ in spelling. The design cannot isolate length from letters or
claim invariance to arbitrary word order.

## Evaluation only

Dev is unchanged, with Jill in the eight logic problems. Words has those
same eight problems with Sue (seen by the original B2 reader), eight with
new three-letter names and eight with new four-letter names, in that order.
Long has eight with new five-letter names then eight with new six-letter
names. Each length block repeats the same worlds. The second person in the
question still predicts unknown, a shortcut in this tiny fixture. These
are paired perturbations, unsuitable for measuring general reasoning.

The C++ formal engine parsed and grounded the 96 stored training variants
and 40 evaluation variants and reproduced all 136 answers. This is a
diagnostic for the specialist and input glue. It does not revise the
approved refresh bank or alter any scheduled training.
