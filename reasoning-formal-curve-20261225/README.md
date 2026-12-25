# Formal-v1 told in 3, 6, 12 and 24 taught wordings a slot · 25 December 2026

The questions of `reasoning-formal-20261222` (formal-v1: logic, looking ahead with chances, counting), told again with fewer or more of lessons' own sentence templates, for a curve of how well the input glue reads held wordings against the number of wordings it learned from (Learning Lab #440; stage C p2 on the 2B reads held wordings at .76 a sentence and .23 a problem; literature note 154: the number of distinct templates matters).

| Folder | Taught templates a slot | Held templates a slot |
|---|---:|---:|
| `w3` | 3 | 6 |
| `w6` | 6 | 6 |
| `w12` | 12 | 6 |
| `w24` | 24 (all) | 6 |

Each folder holds `train` (20,000), `shown` (8), `dev`, `long` (256 each) in its taught templates, `words` (256) in the held ones, and `digits` (85): dev's counting rows with every number times 1000, in taught templates, so only the length of the numbers is new.

Two larger held sets, byte-identical in all four folders, on the 768 problems no training row holds (dev, words and long):

- `held_all` (768): told in lessons' 6 held templates a slot, so a curve reads ~800 whole problems (literature board 2698: seed noise sets the ceiling past ~800 rows; 3 seeds an arm).
- `other` (768): told in another writer's templates, `wordings-gemini-en.json` (writer `model:gemini-4-neon`, 24 a slot with rewrite axes; Lab #2411), all but six the coordinator set aside on reading (c_lose 7, 11, 12, 15, 20 name a kind of item; c_give 19 names the two by order; board 2692).

`REVIEW.md` shows every template of both files rendered with one problem's values, by slot, for a reader to check who acts, who receives, which way a rule goes, negation and the number (Hope 2702). Its polarity flags mark negative-slot templates without a negation word and positive ones with one; the seven flagged in lessons' file are double negatives or answered questions that state the record ("Pavel is far from naive", "Would you say Pavel is naive? No."). The problems, their statements, formal text and answers are formal-v1's, row for row; only `prompt`, `statement_ends` and `question_end` change, and `wording` records each sentence's slot, template and axis.

- **Nested and paired.** One seeded order per slot (seed 0): w3's templates are the first 3 of w6's, w6's of w12's, and so on. The held set is lessons' own 6 a slot, the same as formal-v1's `words` split; every folder's `words` file is byte-identical, so runs on different folders read the same held rows.
- **Wordings.** `tools/lab-jobs/kinds/glue-net/code/wordings.json` in the Lab (writer `deepseek-v4.1-flash`, the same as formal-v1); `WORDINGS.json` in each folder lists the taught and held templates with their indices.
- **Made by** the Lab's C++ `build_formal_wordings_bank` (`tools/lab-nn`, `labnn/reasoning/formal_wordings.h`):
  `build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --out wN --taught N --held 6 --seed 0 --digits 1000 --held-all 1 --other wordings-gemini-en.json --other-exclude 'c_lose:7,11,12,15,20;c_give:19' --review REVIEW.md` (the train, shown, dev, words, long and digits files are unchanged by the two added options).
  Every row written is checked by the Lab's exact engine (the formal text gives the recorded answer) and grounded (every name, trait and number of the formal text is in the new prompt). Licence: Lab-generated.

`sha256` of each file: `sha256sum */*.jsonl.gz`.
