# Proof support under added context

This held-only diagnostic follows BOARD 8082. In the formal #284 panel, the
determined logic worlds each have one inclusion-minimal proof and four
background statements. This new panel measures what happens when the same
proof is surrounded by more statements and when a second proof is available
at the same statement count.

| Context | Relevant proof structure | Added statements |
| --- | --- | ---: |
| proof_only | One chain | 0 |
| plus4 | Same chain | 4 |
| plus8 | Same chain | 8 |
| alternate | Same chain and a second two-edge suffix | 8 |

The two suffixes diverge after a shared prefix. Both suffice at the same
depth. The alternate arm replaces two non-supporting rules from plus8 with
the alternative suffix, preserving the total statement count. Shared
statements retain their wordings and relative order. The position of each
clause is randomized once per world, and sentence forms put the condition
either first or last. Under unknown, the original and alternate paths both
lack the necessary initial fact. These rows have a matched nominal depth
and no target proof.

There are **120 worlds and 960 prompts**. Each world has four contexts in
both English and Ukrainian. There are 8 worlds for each depth 2, 3, 4, 7
or 8 crossed with each true, false and unknown label. Each context therefore
has 80 rows of each label across both languages. In alternate, the 160
determined rows have exactly two inclusion-minimal support sets. Every other
determined row has exactly one.

The generator reparses all visible sentences and checks their verdicts with
forward closure and an independent CNF satisfiability oracle. An antichain
enumerator gives minimal support indices. The existing native C++ exact
engine verified **5,232 cases**. These include all 960 complete rows and
independent support-only and blocker probes on one language per world.
Each blocker removes at least one statement from every proposed support.
A fresh unrelated fact in blocker probes meets the native reader's
requirement for a fact about the subject. This ensures the probes establish
loss of the proof rather than a malformed problem.

The [qualification](QUALIFICATION.json) detected zero overlapping records
under the pilot screen across 210,307 named prior rows. All 960 prompts
fit the pinned Qwen chat wrapper at 768 tokens including a 64-token reserve.
At 512, 44 Ukrainian prompts exceed budget in the two eight-added-statement
contexts. Use one common 768-token limit across contexts.

## Readout

Use prompt text only, reset reader state between rows, and keep file order
fixed across arms. The separately stored key contains labels and
zero-based minimal-support positions in the visible statements, excluding
the introductory line and query. Scores include per-arm accuracy, both
members right and gains and losses per paired context. An optional
prediction field named supports carries arrays of claimed positions from
an offline support reader. This independently distinguishes reproducing
any minimal support from reproducing all minimal supports. Do not supply the
scoring key as input.

Rows are repeated views of 120 worlds. Use worlds as uncertainty clusters.
This small synthetic diagnostic uses unary rules. Alternative paths share
a prefix and match statement count, but do not force identical token
counts or cover independent premises. Continue reporting formal #284
depth metrics and the bilingual #283 screen separately. No model outcomes
informed the design.

```sh
python -B reasoning-proof-support-controls-20261228/build.py --engine /tmp/verify-attention-formal
python -B -m unittest discover -s reasoning-proof-support-controls-20261228
python -B reasoning-proof-support-controls-20261228/score.py \
  --key reasoning-proof-support-controls-20261228/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Build the optional native checker from the [#284 verifier](../evaluation-attention-formal-20261228/README.md).
Use the pinned [#242 inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md)
and [#261 chat template](../reasoning-alias-slot-control-20261228/README.md) with audit.py.
