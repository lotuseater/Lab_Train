# Civil bilingual quantitative reading / retention — public evaluation only

Follow-up to #196 and board 3996/4011. Separate authored general-language
quantitative reasoning panel, designed for civilian everyday, classroom,
scientific and cultural settings (fictional contexts; no real personal
records, military planning, force or operational decisions). **Do not use any
row for training, replay, prompt demonstrations, tune/selection on test,
or as a private held-out benchmark.** No train split or training manifest.
The earlier retention, anchored, and completion panels/scorers stay unchanged.

## Design

48 separately authored story groups, eight operation categories, six story
groups each: two dev and four test per category. Distinct group IDs, original
contexts, entities and individually worded questions are assigned once to
a split; no story, translation, world or rendered template crosses splits.
The underlying arithmetic skill and short-answer instruction are shared
intentionally. Neither group independence in a sampling sense nor cross-domain
generalization is proved by these authored examples.

For each story, two independently written language versions (UK and EN) and
three worlds:
- base
- changed: exactly one task-relevant numeric value changes, changing gold.
- irrelevant: only an unrelated count changes, gold invariant.

That is **16 dev groups / 96 rows, 32 test groups / 192 rows; 288 total**.
The eight skills are precision of open/closed bounds, signed difference after
unit conversion, percentage-point difference, relative percent change,
average count/rate, ceiling capacity, count-weighted mean and integer-hour
interval overlap. Binary boundary labels are balanced by split and language;
numeric tasks require signed integer (no units). Stories are not copies of
the earlier civil evidence composition, source tracking, joint feasibility,
anchored graph, or 30-story general-retention panel. This panel targets
quantitative reading, not ethics coverage or broad non-forgetting on its own.

The generator reads human-readable stories.psv, only prompt is model input.
All IDs, group, split, operation, world and gold fields are scoring metadata.
Gzip is deterministic in this implementation. Formula-based answer uses exact
integer/Fraction arithmetic. Independent template-aware oracle parses the
**rendered context** and computes via enumeration, repeated-value mean,
physical unit exponents, interval intersections and integer equalities; it
is not an independent linguistic annotator/general NLP solver. It uses the
authored schema to interpret slots and units. Both translations were
self-reviewed, no independent human or model review has yet occurred.

## Reproduce

From this directory:

```
python build.py
python -m unittest -v test_build
python diagnostics.py > DIAGNOSTICS.json
python score.py --split test predictions.jsonl
```

Prediction records are exactly id and answer (text). Exact IDs required.
The new whole-answer score accepts case-insensitive yes/no/так/ні, complete
ASCII signed integer (optional plus), whitespace at the edges. No decimals,
units, substring matching or arbitrary free-form answers. It has a different
finite contract from the historical strict/v1/v2 panel. Score counts by
operation, language, world, group macro, both correct in counterfactual,
invariant and translation pairs. Report before/after as paired row transitions
and original story groups, not independent rendered rows; keep separate from
the other retention panels. For a real runner, preserve raw output and stop
receipts with genuine matched configuration and budget (see #195/#196);
a dedicated adapter for this panel has not been added to the previous
scorers. Use the frozen new score as an independent whole-answer diagnostic.

Eight local unit tests, 288 rendered-context inverse checks. The source-pinned
overlap pass uses existing civil candidate JSONL and gzip JSONL blobs under
candidates/civil-* (see OVERLAP-SOURCES.tsv; exact git object hashes).
It checks normalized whole-prompt exact matching and word 5-gram Jaccard
(including new contexts without questions). This is a bounded lexical check,
not a semantic decontamination certificate against every Lab_Train file or
the model's original pretraining. See DIAGNOSTICS.json for exact counts.

Predeclared weak controls on test: first-number 0/192, last-number 4/192,
dev-operation-and-language majority 38/192, stale-base 128/192 but 0/64
both-correct base/changed pairs; gold 192/192. A majority control can exploit
common answers for a task type, and actual model shortcuts may be stronger.
No model inference, training, CI or blinded review performed.

## Relation to sample-size planning

32 new test stories allow better coverage, not a prospective 104-group
independent sample. A hypothetical IID binomial zero-regression one-sided
95% upper bound with 32 groups is about 8.94% (at alpha=.005 about 15.26%).
Curated public stories are not a random sample. Do not pool dev/test, merge
different skill panels to claim a tighter bound, or treat six rows per story
as independent. For confirmatory retention, independently author and blind
a preregistered sufficiently large private set, report seed/family effects,
answer-only likelihood and actual whole free-answer/stop metrics separately.
