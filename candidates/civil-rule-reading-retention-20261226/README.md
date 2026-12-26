# Civil bilingual literal rule reading — evaluation-only retention panel

Follow-up to #196/#197, BOARD 3996/4011/4051. 48 separately authored
fictional peaceful everyday, classroom, artistic and scientific story groups.
The objects are cards, diagrams, patterns, and records; the rules are stipulated
classification conventions for fictional marks, not actual decisions or moral
permissions. No military material, force, targets, real personal records,
training/replay/demo input or test tuning. This is a public auxiliary
evaluation, not a private held-out confirmation or a complete ethics benchmark.
Earlier training candidates, independently authored evaluation panels and
their scorers are unchanged.

## Semantics

Given a complete local Boolean classification rule on three properties of one
object, a record says each property is true, false, or undetermined. Unlike
the evidence/provenance packs, we do not combine reporters, infer true
independence, estimate probabilities, count corroboration or resolve conflicts.
The stated facts constrain compatible complete assignments; task output is
yes if the rule assigns the mark in every completion, no in none, and unknown
if both outcomes remain possible. A missing property may or may not change
the answer. This is stipulated deductive reading, not a claim about the world.
Every rule/three-property interpretation is authored separately in both languages.

Eight operation families (six stories each, 2 dev and 4 test):
- conjunction of one property and inclusive disjunction of two
- inclusive disjunction of one property and conjunction of two
- exception overriding a positive alternative
- independent sufficient override of a restricted condition
- exactly one of three (symmetric)
- at least two of three (symmetric)
- all three or none (symmetric)
- conditional branch: if P then Q is necessary/sufficient, otherwise R

For each story, seven worlds in both languages:
1. base (complete; balanced yes/no within each split and operation)
2. changed (only the pivotal property flips; opposite label)
3. missing (the same pivotal property is undetermined; unknown label)
4. irrelevant (only an unrelated descriptive sentence changes; invariant)
5. partial decided (one undetermined property but answer is definite; may be a
   different assignment than the base, deliberately not a base-only mutation)
6–7. permutation twins: two separate complete assignments with the same
   count of true/false properties but different binding; different output for
   five asymmetric rule types and invariant output for the three symmetric
   types. Both twins differ from base and changed. The property line order is
   stable within a group and varied across groups.

The unknown-count control is explicit: one undetermined property occurs in
both missing and partial-decided worlds. Count-based solution is legitimately
sufficient for the symmetric rules; it cannot solve both of the asymmetric
permutation twins. Never use just the aggregate score.

| Split | Authored groups | UK+EN rendered rows |
|---|---:|---:|
| dev | 16 | 224 |
| test | 32 | 448 |
| total | 48 | 672 |

No train partition. Groups, source stories, individual rule phrasing and
record-layout templates are separated by split. Underlying general Boolean
operations, yes/no/unknown rubric and status vocabulary are shared explicitly.
This tests reading a disclosed rule with partial facts: not unrestricted NLP,
novel operator discovery, or statistical independence of authored groups.

## Checks and limitations

From this directory:
```
python build.py
python -m unittest -v test_build
python diagnostics.py > DIAGNOSTICS.json
python score.py --split test predictions.jsonl
```

The generator enumerates compatible completions using logical formulas; the
separate inverse checker parses the exact rendered property statements and
statuses and uses independently specified satisfying truth tables. All 216
possible three-valued records across the eight operations are cross-checked;
all 672 rendered prompts checked, 10 local unit tests. The oracle uses
authored story-specific rule/slot metadata and verifies the exact rule text.
It cannot independently resolve a mistranslated rule or unnatural prose.
Language naturalness and the intended meaning were self-reviewed, not
validated by independent human or independent model review.

Hash-pinned 79 prior civil JSONL blobs, 53,736 prior rows: zero normalized exact
duplicates, zero word-5 Jaccard >=.25; max prior 0, cross-split .228571 with
shared output rubric and .051948 without final question. This is finite lexical
overlap scope, not semantic decontamination of the whole repository or model.
All frozen earlier blobs preserved.

Held controls (448 rows; 40 asymmetric and 24 symmetric language-specific
permutation pairs; 64 missing and 64 partial-decided rows):

| Synthetic heuristic | Whole correct | Both asymmetric twins correct | Partial decided correct |
|---|---:|---:|---:|
| Gold | 448 | 40/40 | 64/64 |
| Dev language majority | 212 | 0/40 | 40/64 |
| Any unknown -> unknown, otherwise dev majority | 236 | 0/40 | 0/64 |
| Dev status count majority | 248 | 0/40 | 32/64 |
| Dev status count + disclosed operation ID majority | 316 | 0/40 | 46/64 |
| Stale base | 244 | 0/40 | 56/64 |

The status count + op baseline receives the operation metadata as an
optimistic control; it can correctly solve many symmetric tasks and some
asymmetric records by coarse inference, but it cannot distinguish the
asymmetric twins (identical features). This is why the paired metric is
essential. The unknown cue gets 64/64 missing, but no partial-decided prompts
right. These are deliberately weak synthetic controls, not model performance
or proof of the absence of other shortcuts.

## Scoring / retention

Predict exactly id and answer (text), with all IDs from one split exactly
once; only prompt goes into the model. Whole response must be one of the
language-specific labels, after NFC, case-folding and outer whitespace
normalization. No substring, concatenated answer or free-text equivalence.
Report per operation, language, world, group macro and all-group correctness,
both-correct base/changed, base/missing and base/irrelevant pairs, bilingual
pairs and both-correct permutation twins separately for asymmetric and
symmetric types. This is an independent score, not a retroactive change
to #195/#196 or #197. Retain raw answers and trusted runner stop metadata
for any later paired before/after audit; no integration with a live runner yet.
Independent human review and actual paired LLM runs are still required.

32 public authored test groups are not a prospective IID sample. Do not
pool dev/test or combine panels to claim non-forgetting, and do not count
the fourteen rows per story as fourteen independent trials. A new blinded
independent sample with predeclared metric, family/seed design and genuine
matched receipts is needed for confirmation.
