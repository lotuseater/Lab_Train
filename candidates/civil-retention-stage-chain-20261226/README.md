# Civil quantitative retention: sequential-checkpoint receipt audit

Follow-up to #199 and board 4117/4126/4145. **No new data, training, queue
request, held-set model reading, or earlier scorer changes.** The three
native requests already exist in the Lab queue; at authoring, none of their
exact lab-results refs existed. The long training run has separate pending/
failure context (board 4052/4072); do not assume a completed long checkpoint.
Work relates only to the existing civil quantitative dev panel.

## Actual queue audit

QUEUE-SOURCES.tsv pins the three exact existing files at lab-queue
`76790ff01421cd7318ad5d19274db72d32d9cc20`. Download them as-is into one directory:

| Stage name in this audit | Queued read |
|---|---|
| parent | civil-quant-dev-v1-base-h100-r5-1226 |
| child | civil-quant-dev-v1-c3-frombase-h100-1226 |
| long | civil-quant-dev-v1-c3-frombase-long-h100-1226 |

All three declare 2B, seed 0, #2767, same compare_set, glue and specialist
weights. The parent-to-child request differs in input.trained and run.mode
(glue_adjacent vs all), run.schedule (absent vs cycle), and run.cycle_moments
(absent vs offload). This is **not** an isolated extra-training-dose contrast.
Child-to-long requests differ in trained checkpoint and the long request's
after dependency only. Actual receipt provenance, training lineage and decode
configuration still need verification; request parity is not execution proof.

## Read genuine receipts when they arrive

```
python stage_chain.py --queue-dir PATH/queue \
  --parent parent.RESULT.json --child child.RESULT.json \
  --long long.RESULT.json --evidence-kind runner_reported \
  --native-include PATH/probabilistic-learning-lab/tools/lab-nn/include
```

A parent-only or parent+child prefix is accepted; long without child is
rejected. Missing stages are explicitly listed; never wait for/fabricate a
failed long result to inspect existing ones. The optional native include
must be the exact #2767 headers (see #199); omitting it gives the independent
frozen whole and first-atom metrics only. With it the real pinned C++23 reader
is invoked; no copy of its semantics. Use the actual JSON result, or explicit
`--parent-pointer /result/compare` etc. if a wrapped receipt includes an
embedded JSON object/string. Input files must be distinct receipt bytes for
distinct stage identities. Each ID, entire prompt and reference must exactly
match #197's 96 dev rows. No tail-only alignment, missing/duplicate rows or
left-to-right reference substitution. Hash each result and verify queue files
without authenticating their other assertions. The evidence_kind is caller
provided. Do not fabricate metadata, infer actual training steps from paths,
or use the synthetic controls as real receipts.

### Control consistency

Each receipt contains original and trained raw strings. Compare the original
answers against the first receipt **byte for byte** and report exact rows and
all-exact authored groups. A trailing newline difference counts as raw drift
even if the whole score is equal. In that case, show within-receipt metrics
and original-drift metrics, but do not emit common-control cross-stage
trajectories/combined comparisons. A parent-only result similarly does not
become a multi-stage experiment. Exact common raw answers are a conservative
check, **not** proof of equal original weight, tokenizer, decoding, seed,
prompt tokenization or actual runtime settings. Observe actual receipt and
run documentation before making any inference. No supplied termination
metadata in this schema: stop reason unknown, stop and joint-with-clean
scores omitted, not guessed from newline/length.

### Analysis

Within every receipt: #199 whole, first, validity (and optional #2767 reader),
row-pair and original-story group transitions. With exact common original:
- Direct trained endpoint comparisons parent->child, child->long and
  parent->long, as available. Do not compare each trained endpoint's
  gain relative to an unvalidated original by subtracting aggregate scores.
- For each metric pattern across original/parent/child/long, record the
  number of rows with each correctness bit string, by operation and language,
  losses followed by recovery, gains followed by loss, groups containing any
  adjacent loss and all-rows-correct group trajectories.
- Both-correct base/changed, base/irrelevant and bilingual trajectories use
  original story IDs, not translations or alternate worlds as independent
  trials. Compute group deltas/any-regression and conditional IID bounds
  via #196. Public authored groups are not IID probability samples, and
  no confidence assertion of non-forgetting or promotion comes from this
  descriptive diagnostic.

## Reproducibility

```
python -m unittest -v test_stage_chain
python stage_controls.py --queue-dir PATH/queue \
  --native-include PATH/include --compact > DIAGNOSTICS.json
```

8 local unit tests, exact hashes on queue files and frozen sources, altered
queue rejection, actual g++14.2 C++23 native reader on format control. 2,880
synthetic per-arm raw output observations across four full-chain and two
prefix controls (repeated same 96 IDs), no model data. All diagnostics are
temporary artificial results, no new dataset records.

* Moving loss: each trained arm has 80/96 strict right. Yet every adjacent
  trained pair has 16 gains and 16 regressions, every authored group has a
  mixed gain/loss. Across original/parent/child/long patterns:
  1011:16, 1101:16, 1110:16, 1111:48. Aggregate equality hides shifts.
* Return loss: an initial loss is repaired then returns (16 rows gain then
  loss, 32 rows loss then gain across the full trajectory), though endpoint
  parent/long comparison shows no regression.
* Format repair: strictly 96 -> 80 -> 96 for parent/child/long; first atom
  and pinned Lab native 96 throughout. This is not evidence of a model
  improvement or regression in actual reasoning.
* Original drift: 16 original raw strings change only by a newline, strict
  scores stay 96/96, but exact original coverage is 80/96 and 0/16 complete
  groups for the child; chain is withheld. Within-receipt diagnostics retained.
* Prefix: parent and child can be read without the missing long result;
  parent alone is explicitly a single comparison, not a chain.

No actual matched model receipts, model-quality verdict or independent human
language review established. Keep held test unopened for actual model tuning.
When result branches appear, use #199/#200 analysis on their legitimate raw
receipts; verify real run metadata, completion status, answer-only NLL and
seed protocol separately.
