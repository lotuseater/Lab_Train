# Training shortcut audit and depth-specific alternatives

This English-language release addresses BOARD 10249 on the pinned #335
tollens and #332 chance-evidence training banks. The audit measures
answer matches for explicitly defined shortcuts. It makes no claim
about arbitrary shorter algorithms or model behavior.

## Tollens

The last-fact polarity alone gets all 11,742 original training labels.
Using facts and up to one rule, with unknown as the fallback, gets
10,546/11,742 (89.8%), including 4,675/5,871 denials. Exhaustive subsets of the
rules, retaining all facts, confirm the recorded minimum proof size
for every denial. The logical proof requirement and the surface
shortcut coexist in the original bank.

The alternative adds a rule whose antecedent is unused. One variant
keeps the denial's proof path intact. The other exchanges its terminal
rule's conclusion with the unused rule's conclusion. Both keep the
same denial, question, statement slots and word/punctuation multiset.
CNF confirms false and genuine unknown respectively. A last-sign-only
reader gets at most one answer per pair. The intact member requires
exactly the declared number of rules. Across depths 1–5 there are
9,350, 1,604, 610, 146 and 32 rows. These are training-world replacements
at the original total row count. The alternative changes the surface
and evidence structure within the pair, so equal row count alone does
not make a token-matched training experiment.

## Chance evidence

On each source row we test repeating an unconditioned probability,
copying the observed binary state, forwarding without the correct
evidence interpretation, and applying each proper prefix and suffix
of the displayed chain as if it were the whole chain. Matches use the
source bank's rounded targets. The audit gives individual counts.
`any_fewer_rules` covers observed-state copy and proper slices, plus
the zero-rule root prior for backward questions. `any_screened`
additionally includes ignoring observation with all forward steps and
feeding the observed state through the chain in forward order on a
backward question.

| Family · depth | Original | Any tested fewer-rule match | Alternative |
| --- | ---: | ---: | ---: |
| Backward · 1 | 3,324 | 271 (8.2%) | 2,454 |
| Backward · 2 | 3,324 | 1,651 (49.7%) | 776 |
| Backward · 3 | 3,324 | 2,925 (88.0%) | 94 |
| Causal · 1 | 600 | 0 (0.0%) | 542 |
| Causal · 2 | 600 | 138 (23.0%) | 174 |
| Causal · 3 | 600 | 305 (50.8%) | 28 |

An alternative group contains both observation states and neither
member matches any screened shortcut at the published precision.
These files retain the original train-format records and IDs. The
independent-roots family is reported separately. The relevant branch
alone gets 2,400/2,400 because the other root is independent, so it is
an evidence-routing family and has no shard in the composition
alternative. The few deeper groups limit any equal-count replacement
study. Training exposure and the hypotheses in BOARD 10249 remain
unmeasured.

All 15,810 exported rows agree with the pinned native engines. The
maximum train-format chat length is 227 for logic and 202 for chance.
Checks cover deterministic regeneration, held/dev separation and
the retained proof size. Keep groups intact and use a separate
experiment before registering these alternatives. No model run.

```sh
python -B audit.py --out /tmp/w72-training-shortcuts
python -B -m unittest -v
```

[Audit, provenance and shard digests](data/AUDIT.json) ·
[Native qualification](data/QUALIFICATION.json)
