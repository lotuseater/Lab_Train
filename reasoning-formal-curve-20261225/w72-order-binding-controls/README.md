# W72 held order and fact-binding controls
BOARD 10953/10962. **Evaluation only; never train or tune on these files.**
The exact source is the existing W72 dev, words and long bank, 256 rows each,
pinned by commit and compressed blob/digest in MANIFEST.json. These are 
counterfactuals of prior held rows, not new independent worlds or a sealed test.
Send the prompt field only; all answer, formal and audit metadata is offline.

| Arm | dev | words | long | total |
|---|---:|---:|---:|---:|
| shuffle (logic / chance, exact same answer) | 168 | 169 | 171 | 508 |
| reassign (logic / counts, changed answer) | 130 | 130 | 134 | 394 |
| shuffle_reassign (logic factorial corner) | 51 | 61 | 53 | 165 |
| binding_pairs (original + reassigned, shuffled order within pair) | 260 | 260 | 268 | 788 |

Statement spans are taken from the existing prompts (UTF-8 byte offsets).
Shuffle changes their order, not the text, formal records, or question.
It is limited to declarative logic and conditional probabilities; narrative
count operations are not randomly reordered because chronology matters.
Reassignment swaps exactly two different people in two fact spans, keeping
all numbers, rules, remaining records, question, and the complete lexical
multiset fixed. It excludes swaps with inconsistent logic, negative
intermediate inventory or unchanged answer. The original source index and
split are retained for joining shuffle/reassign/shuffle_reassign. In the
mixed binding_pairs file, index = 2*source_index + pair position, and 
paired_source_id identifies the two members. Do not feed indexes or edit
metadata to a model. Pair member order is deterministic-random.

The source generator yields changed logic pairs only from false/unknown to
true (87 false and 78 unknown source rows, 165 edits); do **not** treat
the edited-only logic arm as an independent classification bank. Use both
members of binding_pairs, score complete pairs, and group bootstrap by
source row. This avoids rewarding a model that always answers true on the
edited split. Counting has 229 changed pairs. Of original 513 declarative
logic/probability rows, 508 qualify for shuffle; five exact probability
half-step or source-label convention disagreements are excluded, recorded
in MANIFEST. No semantic conclusion is made about the omitted rows.

Build and independent verification:
```sh
python build.py /path/to/w72 /tmp/controls SOURCE_COMMIT
python verify.py /path/to/w72 /tmp/controls
```
The builder uses exhaustive possible worlds for logic, chronological inventory
and exact rational chance recursion. A separate verifier uses CNF DPLL,
independent signed contribution sums, and topological rational probability
propagation; it checks all 1,855 materialized rows, exact byte spans,
question invariance, lexical multiset, changed fact identity and label,
and no cross-split exact prompt overlap. The same build reproduced its bytes.
1,461 distinct prompt texts; pair/world, not materialized slot, is sampling unit.
Five chance exclusions and all no-clean-swap cases are explicitly counted.
No new tokenizer/native trainer/reader or model run has been validated here.
For the matched 16/24-round baseline, compare exact source IDs, separately by
subject and split; report original/shuffled both-correct and order-induced
changes, reassign both-correct and directional errors, and the logic factorial
interaction. Do not compare filtered arm means to the full 256-row mean.
