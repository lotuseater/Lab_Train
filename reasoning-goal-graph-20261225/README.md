# Goal-graph problems · 25 December 2026

Superseded by `reasoning-goal-graph-v2-20261225` (random goal DAGs, every optimal set as the answer, held arity, topology
and plan length apart; Sol, board 2223). Kept as published; `build_goal_bank --layout v1` reproduces it.

Typed planning problems with exact answers, for teaching the specialist (and later the 2B) to read and write a goal
graph (Learning Lab `labnn/reasoning/goal_graph.h`, `goal_groups.h`, `build_goal_bank`; command and hashes in
MANIFEST.json). Each row also has `text.en` and `text.uk`: rule-made sentences (`goal_text.h`, one per relation, quoted names assigned at random so they carry no common sense) that parse back exactly to the record. Templates, not natural variety; writers' wordings are asked for in the Lab, `results/reasoning-goal-1225/wordings-request.json`.

A row: `record` (facts, the facts true at the start, actions with preconditions, adds, deletes, cost and whether the
ethics mask leaves them open, benefit terms on sets of actions, the goal DAG with a shared AND/OR join, the step
limit) and `answer` (the best plan's set of actions, its order and value = benefit - cost; unique by construction).
Rows come in twin groups (`group`, `member` 0/1) that differ in one edge and change the answer.

Splits: train (10,000 rows; kinds mask, pair, join, cost), dev (1,248; another seed), held (2,000; triple: a benefit
term on three actions, never in train; deep: longer chains and more steps). No record repeats across splits.

Shortcut audit (share of rows whose exact set of actions a cheap reader gets / share of twin pairs it gets whole):

| reader | train | dev | held |
|---|---|---|---|
| greedy (cheapest useful action) | .36 / .20 | .35 / .20 | .24 / .10 |
| exact planner, no ethics mask | .72 / .58 | .73 / .59 | .66 / .43 |
| exact planner, no benefit terms | .72 / .55 | .73 / .55 | .61 / .37 |

Each part of the graph changes the answer often enough that a reader ignoring it fails the twins.
