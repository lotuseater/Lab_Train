# Reviewed 21-topic training selection · 20 December 2026

This version contains **105,907 training rows and 2,179 public checks**. It
incorporates the [extended selection](EXTENDED.md), revises 18,472 examples and
adds 2,640 training prompts and 528 separate checks. It keeps the previous
training membership and all earlier public checks. Only the new groups increase
the row counts. Counts of revised rows include instruction changes.

## Rebuild

Use Python 3.12 with SQLite, Node.js 24 and g++ with C++20 support in a full
checkout. From this directory, use a new destination.

```sh
set -eu
python3 -B -m unittest discover -v
python3 -B reviewed.py /tmp/edu-reviewed > /tmp/reviewed-report.json
cmp reviewed/REVIEWED.json /tmp/reviewed-report.json
```

The default command replays the earlier selections. For a cached build,
`--source DIRECTORY` takes the immediate **extend.py** export from #136.
`--check FILE` takes the original 15 December check.jsonl. The builder verifies
both inputs, the output [manifest](reviewed/REVIEWED.json) and all three
compressed mirrors. Manifest hashes cover uncompressed bytes.

- Train only on `train.jsonl`, preserving any system instruction. Feed prompt
  and response as the user and assistant turns. Exclude metadata.
- Keep `check.jsonl` separate, withholding the reference answers at inference.
  All 1,651 previous checks remain at the start of the file.
- `weights.json` retains the original order and weights. Separate raw-line
  hashes keep all 8,280 Values and 1,120 Politics rows byte-identical to #134.
- `selection.json` records the counts and hashes. `changes.jsonl` retains
  earlier revisions and includes [this stage's edits](reviewed/edits.jsonl.gz).
  Use `revised_from` to recover the preceding ID.
- The [new train](reviewed/delta-train.jsonl.gz) and [new check](reviewed/delta-check.jsonl.gz)
  files are subsets of the full export. Never concatenate successive exports.

## Existing training examples

| Topic | Revised | Audit and change |
|---|---:|---|
| Logic | 13,902 | Align the instruction with the target. Of 6,933 requests for a proof, 2,780 had a bare unknown marker. Specify when no proof can be given. The other 6,969 now explicitly request a marker alone. |
| Ukrainian | 1,890 | Improve 1,380 instructions, 108 questions, 215 punctuation targets and one incorrect extraction. Give 186 previously unanswered questions the same short format as answered ones. |
| Software engineering | 1,055 | The old request ended in a partial FLAG prefix even though the target repeated it. Specify both complete three-line forms and keep the recorded rules, runs and labels. |
| Spatial | 916 | Make direction and angle conventions explicit. In 169 prompts, “all the way around” was used for a half-turn. Interpreting those as full turns changes 156 final answers. |
| Physics | 518 | Replace shorthand with bilingual mechanics questions specifying the relevant frame, quantities or assumptions. Recompute each worked result. |
| English evidence | 115 | State what is known about survey volunteers without claiming who reported their opinion. |
| Planning | 57 | Specify when the room becomes free again. An afternoon-only reading contradicted 37 morning schedules. |
| Python | 19 | Clarify input contracts and replace defective solutions. Cases include negative scores, simultaneous arrivals and departures, equality versus object identity and boundary conditions. |

FLDx2 edits retain verdicts, fact references and proof identifiers. They include
corrections to verb agreement in 4,250 prompt bodies and 146 answers. The tests
compare normalized premises and hypotheses with the 98 original specialist
development cases. They do not establish semantic entailment for arbitrary
legacy prose. The 186 Ukrainian abstentions retain the source judgments. The
previous short format had 707 answers and no abstentions. One separate faulty
extraction had taken “13” from an audience figure of 13.3 million instead of
using the season explicitly stated in the passage.

The Python cases retain their original MBPP attribution, Austin et al. (2021),
[CC BY 4.0 as recorded by the source](https://creativecommons.org/licenses/by/4.0/).
The revised instructions and code are new. [Source pins and replacements](program_review.py)
identify each task. Only newly authored code runs in the tests. Existing
[source verification limits](../../provenance/RIGHTS-AND-INTAKE.md) still apply.

## New practice

The 330 groups keep translations and related variants together. Training
receives 275 groups, 1,400 Ukrainian and 1,240 English prompts. The other
55 groups are public regression checks.

| Family | Train | Check | Scoring focus |
|---|---:|---:|---|
| Boolean witnesses | 900 | 180 | Enumerate all satisfying strings and show which individual rule deletions change the verdict. |
| Rational limits | 360 | 72 | Distinguish removable singularities, opposite one-sided infinities and matching infinities. |
| Hinge equilibrium | 300 | 60 | Solve for signed force, including no solution and an unrestricted force at the pivot. |
| Virtual park routes | 240 | 48 | Recompute the displacement after a single leg changes. |
| Simulator rotations | 240 | 48 | Rotate a signed offset around a pivot by a quarter, half, three quarters or a full turn. |
| Ukrainian reading | 160 | 32 | Separate actual dates, scheduled dates, decimal distances and missing information. |
| Mock tool arguments | 160 | 32 | Identify the missing field, or return a complete request, using only the selected draft. |
| Classification metrics | 160 | 32 | Vary the designated positive class independently of a one-count change. Handle zero denominators explicitly. |
| Survey bounds | 120 | 24 | Determine what holds for every possible response by the remaining visitors. Split equally between analysis and English evidence. |

The checks share templates with training. A passing replay establishes the
data and split identities. Tokenization, masks, private overlap, actual topic
exposure and trained accuracy require separate measurement.
