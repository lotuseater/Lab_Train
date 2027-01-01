# Controlled unknown dose for Stage C

Use Python 3.12 with the word train file from reasoning-query-13586 and
the C++ solve_fields executable in probabilistic-learning-lab.

    python build.py word.jsonl.gz scratch /path/to/solve_fields

Training only. Choose one alternative. Never concatenate arms. Keep
#480 and #553 held including translations and related premise groups.
No evaluation input is needed by the generator. It checks the source
content digest, solves the affected records and checks byte boundaries.
See regenerated.txt for compressed digests from the experiment.

All arms have 1,024 rows. Base retains 91 EN unknowns. Repeat replaces
192 English positives and negatives with replays of the original
unknowns (832 distinct prompts). En and both instead create 192 distinct
unknowns by removing the link to a queried person's rule or asking
about an absent trait. These derivatives use CC0 training groups.
Both assigns 96 changes to each language, with 48 of each mechanism
per language. Paired definite translations move into the remaining
positions. Thus en and both retain the same formal sequence and class
dose, with a different allocation of languages. Prompt length and
token budgets can vary. These tasks are research alternatives for a
writer comparison. Do not replace a live run or a parent bank in place.
