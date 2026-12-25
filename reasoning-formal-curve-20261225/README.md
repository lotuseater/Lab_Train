# Formal-v1 told in 3, 6, 12 and 24 taught wordings a slot · 25 December 2026

The questions of `reasoning-formal-20261222` (formal-v1: logic, looking ahead with chances, counting), told again with fewer or more of lessons' own sentence templates, for a curve of how well the input glue reads held wordings against the number of wordings it learned from (Learning Lab #440; stage C p2 on the 2B reads held wordings at .76 a sentence and .23 a problem; literature note 154: the number of distinct templates matters).

| Folder | Taught templates a slot | Held templates a slot |
|---|---:|---:|
| `w3` | 3 | 6 |
| `w6` | 6 | 6 |
| `w12` | 12 | 6 |
| `w24` | 24 (all) | 6 |

Each folder holds `train` (20,000), `shown` (8), `dev`, `long` (256 each) in its taught templates, `words` (256) in the held ones, and `digits` (85): dev's counting rows with every number times 1000, in taught templates, so only the length of the numbers is new. The problems, their statements, formal text and answers are formal-v1's, row for row; only `prompt`, `statement_ends` and `question_end` change, and `wording` records each sentence's slot, template and axis.

- **Nested and paired.** One seeded order per slot (seed 0): w3's templates are the first 3 of w6's, w6's of w12's, and so on. The held set is lessons' own 6 a slot, the same as formal-v1's `words` split; every folder's `words` file is byte-identical, so runs on different folders read the same held rows.
- **Wordings.** `tools/lab-jobs/kinds/glue-net/code/wordings.json` in the Lab (writer `deepseek-v4.1-flash`, the same as formal-v1); `WORDINGS.json` in each folder lists the taught and held templates with their indices.
- **Made by** the Lab's C++ `build_formal_wordings_bank` (`tools/lab-nn`, `labnn/reasoning/formal_wordings.h`):
  `build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --out wN --taught N --held 6 --seed 0 --digits 1000`.
  Every row written is checked by the Lab's exact engine (the formal text gives the recorded answer) and grounded (every name, trait and number of the formal text is in the new prompt). Licence: Lab-generated.

`sha256` of each file: `sha256sum */*.jsonl.gz`.
