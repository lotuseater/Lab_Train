# Bilingual attention scale screen

Fixed public held-only screening panel for BOARD 8011 and 8013. It gives
**4,096 separately generated worlds, one primary row per world**. The 16
family × language × length cells have 256 rows each. English and Ukrainian
rows use separate generated instances. Each row has one domain, one question
and one exact integer answer.

| Family | Evidence to retrieve and combine |
| --- | --- |
| Balance | Bind signed changes to the queried container and sum them. |
| Overlap | Read both room calendars and count their common integer hours. |
| Allocation | Bind the owner and supplier roles, then count the common suppliers. |
| Transfer | Distinguish incoming and outgoing tickets, then subtract the totals. |

Short rows have six source facts. Long rows have 14 or 15 facts and generally
require more relevant facts or evidence selection within a larger context.
Two sentence forms per relation vary the location of key fields, except where
grammar requires fixed ordering. A separate evaluator verifies the rendered
record and answer by reparsing the visible prompt and counting individual
units or memberships. The manifest records the fixed seed, CC0 provenance,
counts and exact hashes.

## Matched evaluation

- Every arm uses the exact same held input file order and prompt text.
  Keep IDs outside the model, reset state between rows, and reserve
  **768 tokens** for every arm. With the pinned Qwen wrapper and a 64-token
  generation reserve, all rows fit 768. At 512, 88 Ukrainian long rows
  exceed budget.
- Use existing frozen arm weights for this screen when a matching reader is
  available. Keep the #278 direction pairs and #279 witness intervention as
  separately scored diagnostics. Keep all rows here outside CE and exemplar
  prompts, and use separate fresh worlds for subsequent confirmation.
- Prediction JSONL rows require an ID in the id field and a response in
  answer. Free-answer exactness checks the entire response, allowing only
  surrounding whitespace. The optional record field measures exact
  extraction and joint record-and-answer correctness separately. A record
  has an ordered query list and a facts list with all source tuples,
  including duplicates. Fact order does not affect the score. The tuple
  schemas are [bin, signed_delta], [room, start, end], [owner, supplier],
  and [sender, receiver, count] respectively. The free prompt requests just
  an integer. Use the record measurement only when it is planned for both
  arms, via a separate extraction pass or matched record interface.
- Optional row fields prompt_tokens, generated_tokens and elapsed_ms
  report sample counts, totals and medians. Use comparable timing boundaries
  across readers.

The scorer gives pooled and stratified counts, paired wins and losses,
exact McNemar p (log10 p when too small to print as a float) and 95%
paired world percentile intervals from 10,000
fixed-seed resamples. The primary panel has one row per world. Subgroup
comparisons are descriptive and unadjusted.

Always answering zero gets 1,149 of 4,096 rows correct, including
534 allocation and 559 overlap rows. Use the same answer protocol in
each arm and inspect the family breakdown.

The panel has 4,096 generated worlds across four task families. Common
wording and shared item design can correlate errors across worlds. Its
intervals are conditional on this generator, so the row count does not
establish 4,096 independent-equivalent general reasoning measurements.
Long rows measure binding and evidence selection in longer contexts. A
two-point gain and training-seed variance would need separate confirmation.
The public prompt and scoring key are separate. The lexical audit detected
zero matches against 208,931 named rows, including frozen CE #242. The
audit does not rule out paraphrase overlap or previous exposure to the
tasks. No model results informed the design. [Qualification](QUALIFICATION.json)

## Reproduce

Use Python 3.12 or later for the paired scorer.

```sh
python -B evaluation-attention-scale-20261228/build.py
python -B -m unittest discover -s evaluation-attention-scale-20261228
python -B evaluation-attention-scale-20261228/score.py \
  --key evaluation-attention-scale-20261228/data/held-key.jsonl.gz \
  --predictions candidate.jsonl --reference reference.jsonl
```

For audit reproduction, provide the pinned [#242 inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md)
and [#261 chat template](../reasoning-alias-slot-control-20261228/README.md) to audit.py.
