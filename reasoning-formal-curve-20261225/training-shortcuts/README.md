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

## Source-world support, depth scoring and CE tokens

Follow-up to BOARD 10276 and 10285. The support receipt counts rows,
complete groups and unique source worlds per depth across original,
screened and held data. A world may supply more than one logic query,
so groups can outnumber worlds. The logic depth-5 training shard has
16 worlds and 64 Stage C answer tokens per complete pass. The backward
depth-3 training shard has 47 worlds and 376 answer tokens. More draws
from the same groups increase token exposure and leave those world
counts unchanged.

The frozen tollens held bank has 7 worlds at depth 4 and 2 at depth 5.
Of those, 3 and 1 respectively have path-broken twins; the last-sign
shortcut fails every path-broken item. The chance held screen passes
36, 15 and 2 complete backward worlds and 28, 9 and 6 complete causal
worlds at depths 1–3. The separate screened score uses those complete
pairs. Treat the depth-5 logic and screened depth-3 backward cells as
small diagnostics. Report within-depth counts before interpreting an
equal-depth average.

```sh
python -B support.py inventory --ce-fixtures /tmp/w72-shortcut-ce.jsonl
python -B support.py score --bank w72-tollens --predictions held-replies.jsonl
python -B support.py score --bank w72-chance-evidence --predictions held-replies.jsonl
```

Depth scoring preserves the existing raw-reply parsers and reports
exact rows and complete groups for each depth plus an unweighted
mean over represented depths within each family. Tollens reports sign
and path pairs separately. Include incomplete groups in the score;
resample by source world for any uncertainty analysis.

The native receipt uses the Stage C text reader with the pinned
Qwen tokenizer, context 512 and answer cap 256. It counts the
supervised answer span including the separator newline, once per
stored row. It is a one-pass count of the native labels. For a
trained arm, also report the actual cumulative labels from replay
receipts, the stopping point and the number of distinct worlds drawn.
B2 formal targets have a different layout and no B2 CE count is
claimed here. The equal-row proposal remains an experiment design;
these are inventories and a scorer, and no arm was registered.

To reproduce the token receipt, compile `native_ce.cpp` with the
pinned `formal_stage_c_text.h`, native tokenizer callbacks,
`LABNN_VISION_TOKENIZER`, the Lab tokenizer headers and nlohmann JSON.
Link zlib and PCRE2-8 and run the checker with the Qwen tokenizer
directory and the fixtures emitted by `support.py inventory`.
The checker rejects truncated prompt or answer spans.

[World and held-shortcut support](data/SUPPORT.json) ·
[Exact Stage C answer-token counts](data/CE-SUPPORT.json)

## Logic feature correlations and one-edit twins

For BOARD 10307, the feature audit reports one-vs-rest Pearson r for
each gold label in depth cells with at least 100 rows. On w72 records
without a recorded depth, the cell is the longest simple backwards
query path in the rule graph, including either premise of a
conjunction. This structural depth is defined even for unknown
queries. The tollens cells use recorded witness depth. Forward closure
is the number of synchronous rounds that add facts for the asked
person, with positive premises and signed conclusions. It does not
include contraposition. Constant features or labels have null
correlations. Small depth cells show counts.

The audit counts the asked person's name in the statement text and
adds a separate count for occurrences of the queried trait. A rule
concludes the queried trait, since person names do not appear as
rule conclusions in this grammar. Rules per fact includes both
affirmed and denied fact statements.

On original w72 training logic, the largest of the requested count
correlations is rules versus unknown at structural depth 3
(r=0.659, n=1,261). The largest closure result is unknown at depth 5
(r=−1.000, n=980). The largest #335 train hit is forward closure versus
unknown at depth 4 (r=0.242, n=146). The #347 paired training cells with
enough rows have no threshold hit among these features. This is a
descriptive audit on pinned data.

The follow-up export contains 480 train-only rows from 192 original
w72 training worlds at depths 2–5 and 48 fresh single-step worlds. At each structural depth 1–5, 24 true and 24 false
queries have a twin changed to genuine unknown by editing one
antecedent field to a trait already in the world. Only that sentence is re-rendered. At depths 2–5, a shared
irrelevant chain in both members keeps forward-closure depth equal.
The fresh single-step worlds use a shared auxiliary rule.
Every measured count is exactly equal within the pair. Across the
pooled set, each nonconstant feature has r=0 for settled versus
unknown. Constant features remain undefined. The two settled classes
can differ from each other; the export does not measure training
effects. All 480 native engine and B2 pointer checks pass.

```sh
python -B feature_audit.py --out /tmp/w72-feature-audit.json
python -B feature_twins.py --out /tmp/w72-feature-twins
python -B -m unittest -v
```

[Correlations](data/FEATURE-AUDIT.json) ·
[Twin manifest](data/FEATURE-TWINS.json) ·
[Native qualification](data/FEATURE-QUALIFICATION.json)

## Mandatory rules and label balance

For BOARD 10446, remove each rule in turn and ask the exact CNF oracle
whether the opposite value is now possible. Necessary rule indices are
zero-based in original statement order. A settled row justified by
facts alone can have zero mandatory rules. An unknown row has no
settled-proof certificate, so its count is null. The number of
individually necessary rules is distinct from parallel inference
rounds and the minimum number of rules in a sufficient proof.

| Source and stated depth | Settled rows | Mean mandatory rules | Mean mandatory / stated |
| --- | ---: | ---: | ---: |
| #347 screened logic, 4 | 73 | 4.00 | 100% |
| #347 screened logic, 5 | 16 | 5.00 | 100% |
| #351 confirmation, 4 | 200 | 2.51 | 62.75% |
| #351 confirmation, 5 | 200 | 2.805 | 56.10% |

Declared depth can differ from mandatory count even when the minimum
number of inference rounds is correct. #351 has alternative routes of
the same depth. Only one formal copy of each bilingual #351 row enters
the audit. Gold agrees with the exact oracle on all 32,362 audited rows.

The raw receipt shows gold-label shares by stated depth and by
mandatory-rule count, with an explicit uncertified bin. In original
w72 training, unknown falls from 53.6% at structural depth 1 to 8.6% at
depth 5. In the balanced contrast file, the settled member's
`mandatory_rules` defines the pair's stratum. Each group has one settled
and one unknown row; true–unknown and false–unknown are separate
comparisons. The unknown member remains uncertified. The file includes
the 97 pinned matched-denial path controls. Keep train and held sources
apart and count independent worlds before aggregating groups. The
frozen splits and labels are unchanged.

```sh
python -B certify_rules.py --out /tmp/w72-certified-rules
python -B -m unittest test_certify_rules -v
```

[Audit and ledger digests](data/CERTIFIED-RULES.json)

## Branch merges and w72 follow-up

For BOARD 10497, w72 train structural depth 1 has 1,908 rows (1,022
unknown) and depth 5 has 980 (84 unknown). Both meet the 100-row
minimum. On w72 held structural depths 4–8, 118 rows include 95 settled
queries. All 95 have exactly as many mandatory rules as their stated
structural depth. The mean ratio is 1.00, above CD1's 0.60 threshold.

For BOARD 10524, the merge ledger marks a conjunction as a branch
merge when neither premise is a directly stated fact for the asked
person and each can be derived by forward chaining without using the
other premise or the tested conjunction. Shared earlier ancestors are
allowed. The ledger separately labels fact-premise conjunctions,
serial dependencies and premises without a forward derivation. It
joins the original rule certificate by source and ID.

There can be multiple valid routes through different merges. A row
with no individually mandatory branch merge can still require the
class of marked merges. The class-removal test removes all marked
merges together and asks whether the exact gold still follows.

| #351 confirmation depth | Settled worlds | A specific merge is mandatory | Some marked merge is required |
| --- | ---: | ---: | ---: |
| 4 | 200 | 32 | 56 |
| 5 | 200 | 40 | 72 |

Unknown rows have null certificate counts; the contrast file carries
their settled partner's counts for paired grouping. The English
certificate is the one formal record used for each #351 bilingual case.
The scorer reports literal-label accuracy and false unknowns separately
by gold label and certified bin. It does not estimate an effect of
training order.

```sh
python -B merge_readout.py build --out /tmp/w72-merge-readout
python -B merge_readout.py score --source w72/held_all --predictions raw-replies.jsonl
python -B -m unittest test_merge_readout -v
```

[Merge report and ledger digests](data/MERGE-READOUT.json)
