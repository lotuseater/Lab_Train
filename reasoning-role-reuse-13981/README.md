# Reusing the same symbol in two roles

Derived from [the predicate transfer bank](../reasoning-transfer-13862).
These are alternative renderings of the very same worlds. Never concatenate
the arms as independent examples or register them as a fresh holdout.
Do not replace live training banks. These files are diagnostic.

The English and Ukrainian statements use single-letter identifiers.
A record can name a person z and a property z. The formal slots disambiguate
them. Renaming only the person preserves all facts and conclusions up to
that renaming. Text byte lengths and all boundaries stay fixed.

| File | Rows | Use |
|---|---:|---|
| balanced |576| Training alternative. In four even-numbered worlds replace one person's name by the focus conclusion. Choose the bearer in two worlds and the other person in two. |
| cross |128| Evaluation. Same balanced convention on new combinations. |
| shift |128| Evaluation. Use the rule premise instead of its conclusion. |
| confounded |576| Shortcut control only. In four worlds always rename the bearer of the premise. |
| head, body |128 each| Evaluation for that shortcut, reusing conclusion or premise respectively. |

For the control, a question like “Does z have z?” gives away that an
answer can be proved when the conclusion supplies the name. In the
balanced arm an identical question form can also have insufficient
evidence. The changed subset is balanced over name match per answer
and language. Assignment is by world, so particular symbols can still
correlate with roles. This probes homographs in abstract logic, not
natural-language coreference.

Use the original train bank as baseline and its held kind 0 rows as
the unchanged comparison. For an isolated training run copy exactly
one training alternative to train.jsonl.gz in scratch. The two arms
overlap each other and the original. Count them separately.

Run python3 build.py to regenerate. With SOLVE pointing to the compiled
[solve_fields](https://github.com/lotuseater/probabilistic-learning-lab/blob/main/results/glue-args-13503/solve_fields.cpp),
run python3 verify.py. It checks the per-language balance, preserved
lengths, one-hop answers independently and all 1,664 records with
the C++ engine. No tokenizer length guarantee beyond byte-token tests.
