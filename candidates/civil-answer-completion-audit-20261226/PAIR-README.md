# Paired completion/retention audit v1 (append-only follow-up to #195)

BOARD 3978 and 3928: preserve raw decoded outputs, whole answer, first content,
and actual runner-reported stop metadata separately. Do not count translations,
counterfactual variants, multiple questions or recodings as independently authored
problems. This is an auxiliary receipt comparison, **not** the Lab promotion gate,
not a new dataset, and not a model run. All six #195 files and upstream scores
remain frozen (PAIR-SOURCES.tsv; underlying SOURCES.tsv).

## Usage

```
python paired.py --panel retention --split test \
  --before before.jsonl --before-meta before.meta.json \
  --after after.jsonl --after-meta after.meta.json
```

Or select `--panel anchor`. Score dev and test separately; never pool them to make
a held-out assertion. Raw JSONL uses the original #195 schema (id, output,
finish_reason). Both arms must cover exactly the same frozen IDs, including
explicit empty outputs; no imputation or filtering to both-answered rows.

A separate JSON manifest for each arm must contain exactly these fields:

* panel (retention or anchor), split (dev or test)
* dataset_sha256: SHA256 of the precise compressed panel file
* tokenizer_sha256, prompt_format_sha256, decode_config_sha256: SHA256 of the
  tokenizer manifest, prompt rendering contract (including formatting), and
  complete decode configuration (including sampling, stop handling and limits)
* runner_revision: runner code identifier, max_new_tokens: positive integer,
  decode_seed: nonnegative integer
* evidence_kind: synthetic or runner_reported
* arm: distinct label, checkpoint_manifest_sha256: checkpoint identity digest,
  raw_sha256: digest of the exact raw JSONL bytes

All hashes must be lower-case 64-digit hex SHA256. All fields except arm,
checkpoint_manifest_sha256 and raw_sha256 must agree across arms. Same weights
with two routing choices can share a checkpoint digest. Report a single paired
seed at a time. A manifest must come from the legitimate runner or its actual
metadata, not be fabricated to satisfy the interface. The script verifies panel
and raw bytes, field types and parity of declared metadata; it does **not**
authenticate the other digests, runner assertions, stop reasons, token budgets,
or model identities. Prompt/config/tokenizer parity is the caller's obligation
backed by actual receipts; do not create a false comparison when absent. The
example controls use explicitly synthetic placeholder digests. No raw model
predictions for these specific two panels were available to this author.

## Measurements and statistical caution

For each separately reported binary metric (strict/v1/v2 whole, structured
whole/valid, first correct, clean stop and correctness jointly with clean stop),
report gains, losses, both true, both false, before/after totals, by language;
also report reason and residue transition counts. Metric transitions concern the
event in question (e.g. clean stop), not necessarily correctness.

Group on original story/graph ID. Report equally weighted group macro deltas,
all-rows-correct group transitions, and group **any regression**, any
improvement, and both. A group can improve on one row and regress on another;
an all-rows-correct binary metric alone masks this case if the group is
imperfect in both arms. Row-level totals are descriptive. Exact upper
Clopper-Pearson limits (one-sided 95% and 99.5%) use the number of groups with
**any regression** as the binomial event and original authored groups as
denominator, only as sensitivity under hypothetical IID group sampling.
This is not a confidence guarantee for curated groups, and is not the Lab's
net-task promotion/non-inferiority rule. No adjustment for multiple metrics,
languages, seeds or selection. For actual promotion preregister the primary
metric and family, independent sampling, meaningful non-inferiority criterion,
seed protocol and held-set exclusion; report answer-only NLL independently from
free generation. Do not use first atom or favourable strata alone.

At zero observed group regressions, upper event bound is
`1 - alpha**(1/N)`. At alpha=.05, 59 IID groups are needed for bound <=5%;
at alpha=.005, 104. The frozen test split's 15 retention groups and 8 anchor
groups cannot settle such a claim:

| test panel | rows | authored groups | upper .05 (groups) | incorrect row-IID calculation |
|---|---:|---:|---:|---:|
| retention | 180 | 15 | 18.1036% | 1.6505% |
| anchor | 320 | 8 | 31.2344% | 0.9318% |

Even these group-based bounds assume hypothetical IID groups, not established
by the authored public panel. At alpha=.005 the bounds are 29.7578% and 48.4331%.

## Regression checks

```
python pair_controls.py retention test
python pair_controls.py anchor test
python pair_diagnostics.py
python -m unittest -v test_paired test_audit
```

Five predeclared contrasts for all 1,000 source rows over four separate
panel/split runs (5,000 paired rows, 10,000 generated temporary output records):

1. Identical correct arms: zero discordance, **not** zero risk.
2. One wrong->right and one right->wrong per group: unchanged overall score,
   every group regresses on some row and improves on another; all-rows-correct
   group count stays zero.
3. Correct content in both arms, length->EOS for one row/group: termination
   and joint correctness improve, whole and first content unchanged.
4. Correct repeated answer at length limit -> one correct at EOS: whole and
   joint improve, first content unchanged.
5. Two wrong->right, one right->wrong per group: aggregate improves by one
   per group, but every group has a regression and no group becomes perfect.

The compact PAIR-DIAGNOSTICS.json records the checked contrasts and sensitivity
bounds. Detailed group/language counts and receipt validation are reproduced by
the scripts. These are controlled synthetic checks, **not** independent model
examples, actual decode results, human review, or evidence of non-forgetting.
