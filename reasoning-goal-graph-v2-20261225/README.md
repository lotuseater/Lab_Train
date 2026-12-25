# Goal-graph problems, v2 · 25 December 2026

Planning problems with exact answers for teaching the specialist (and later the 2B) to read and write a goal graph
(Learning Lab `labnn/reasoning/goal_graph.h`, `goal_groups.h`, `goal_text.h`, `build_goal_bank`, layout v2; command and
hashes in MANIFEST.json). Replaces `reasoning-goal-graph-20261225` (v1) after Sol's review (board 2223): v1 used one
fixed goal DAG, kept only unique answers, and its held split changed sizes and plan length together.

A row: `record` (facts, start, actions with preconditions, adds, deletes, cost and whether the ethics mask leaves them
open, benefit terms on sets of actions, a goal DAG with AND/OR joins and shared subgoals, the step limit), `answer`
(`optimal`: every set of actions that reaches the root with the best value, value = benefit - cost; a reader is right
when its set is one of them; `plan` and `actions`: the planner's own pick), and `text.en` / `text.uk` (one sentence per
relation through the Lab's shared writer `relation_text.h` with the rule-made `program-wordings.json`, two taught
sentences per relation and language; dev rows also carry `text.en_held_words` / `text.uk_held_words` in the one held
sentence per relation, for wording transfer; every text parses back exactly; names assigned at random so they carry no
common sense). A writer's wordings, when they arrive, replace the file and the bank is redrawn with the same records.
Rows come in twin groups (`group`, `member` 0/1) that differ in one edge and change the answer.

Splits: train 10,000 (kinds mask, pair, join, cost, tie; goal DAGs of depth <= 3 with no goal under
more than two parents), dev 1,250 (another seed), held 3,000, each kind changing one
factor: `triple` (a benefit term on three actions: arity), `topology` (DAGs of depth 4+ or a goal under 3+ parents:
shape), `long` (best plan of 5-6 actions over the trained sizes: order; its twins may be shorter). In `tie` the base has
several optimal sets and its twin breaks the tie with one cost. No record repeats across splits.

Shortcut audit, share of rows right / share of twin pairs right:

| reader | train | dev | held |
|---|---|---|---|
| greedy (all) | 0.37 / 0.22 | 0.36 / 0.23 | 0.35 / 0.20 |
| no_mask (all) | 0.76 / 0.65 | 0.74 / 0.62 | 0.59 / 0.29 |
| no_benefit (all) | 0.77 / 0.62 | 0.76 / 0.61 | 0.63 / 0.39 |

| held kind | greedy | no ethics mask | no benefit terms |
|---|---|---|---|
| triple | 0.19 / 0.00 | 0.92 / 0.88 | 0.38 / 0.00 |
| topology | 0.42 / 0.28 | 0.44 / 0.00 | 0.82 / 0.68 |
| long | 0.45 / 0.32 | 0.41 / 0.00 | 0.70 / 0.47 |

Per-kind numbers for train and dev are in data/SUMMARY.json.
