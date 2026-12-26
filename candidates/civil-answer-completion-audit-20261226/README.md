# Civil bilingual answer completion audit (auxiliary, evaluation only)

This audit addresses BOARD 3881/3891: first answer, whole answer, and generation
termination are different measurements. It does not revise historical strict,
v1, v2 or structured scores, teach any answer or change any train/dev/test file.
All source artifacts are pinned by Git blob hash in SOURCES.tsv at the merged
Lab_Train base after PR #194. Two existing civil panels, both languages, both
splits: 360 general retention and 640 anchored directed order. No new corpus
rows. No LLM outputs, training, teacher-forced likelihood or real EOS measurements
were collected.

## Contract

Run separately per panel (the original scorer modules have overlapping names):
```
python audit.py --panel retention --split test predictions.jsonl
python audit.py --panel anchor --split test predictions.jsonl
```
One record per panel ID, exactly:
`{"id":"<existing id>","output":"<raw decoded continuation>","finish_reason":"unknown"}`.
The actual runner must supply its own reason: eos, delimiter, length, other or
unknown. A delimiter is a runner-recognized stopping condition, not guessed from
punctuation. Strip neither repeated answers nor explanatory suffixes. Missing,
extra, duplicate IDs and invalid schemas are rejected rather than silently
changing denominators. An empty output is represented explicitly. Inputs over
65,536 characters (or retention over 256 whitespace-delimited words) fail
explicitly; no claims beyond this finite contract.

* Retention: original exact and v1/v2 whole-answer grading, unchanged. Auxiliary
  first atom takes the longest recognized whitespace-delimited prefix in the
  **row-local, frozen v2 grammar**, independent of the gold answer. This preserves
  multi-word aliases, numbers and AM/PM. It is not a generic answer extractor.
* Anchor: a complete first JSON value must satisfy the existing task schema;
  whole correctness requires exactly one JSON value with no non-JSON whitespace
  residue, normalized by the frozen scorer. This raw-text wrapper is auxiliary;
  the existing structured scoring consumes already decoded JSON and is unchanged.
  A valid but incomplete set is wrong. JSON duplicates/nonfinite constants and
  malformed values fail. No repair of missing quotes/brackets or concatenation.
* Tail categories: none, repeat (all subsequently parsed atoms equal first),
  conflict (at least one different parsed atom), unparsed (unrecognized residue),
  conflict_and_unparsed. A conflicting atom is a syntactic diagnostic, not a
  full natural-language contradiction judgment. A correct first atom followed by
  "not..." is still only a first-atom hit, and the suffix is unparsed. Arbitrary
  correct free text is not recognized by the finite grammar.
* Clean stop is **only** reported eos/delimiter metadata. A length stop is not
  proof of incomplete semantic content. Clean stop is not proof of correctness.
  First and whole correctness, both joint-with-clean counts, valid first atom,
  reason distribution and tail categories are separate. Unknown is not clean.
  For actual generation, report answer-only teacher-forced likelihood separately
  (requires token-level alignment and an actual model runner).

## Deterministic regressions

```
python controls.py retention
python controls.py anchor
python -m unittest -v test_audit
```

Thirteen predeclared perturbations per source row; 4,680 retention and 8,320
anchor synthetic output records, not written as new dataset rows. Includes
correct EOS/delimiter/length/unknown; repeat inline or at length limit; correct
then wrong and wrong then correct; unrecognized residue with/without conflict;
wrong complete; malformed; empty. Wrong atoms are row-matched changed-world
answers (or valid recognized alternatives) / schema-valid contrasting values.
All 13,000 expectations passed, with group and language/split breakdowns in
DIAGNOSTICS.json. For both panels combined:

| Synthetic output (1,000 each) | First correct | Whole correct | Clean stop |
|---|---:|---:|---:|
| Gold, EOS | 1000 | 1000 | 1000 |
| Gold, length | 1000 | 1000 | 0 |
| Correct repeated, EOS | 1000 | 0 | 1000 |
| Correct then wrong, EOS | 1000 | 0 | 1000 |
| Wrong then correct, EOS | 0 | 0 | 1000 |
| Correct + unrecognized residue, EOS | 1000 | 0 | 1000 |
| Malformed, EOS | 0 | 0 | 1000 |

These are deliberately generated controls, not independent quality estimates
or realized model performance. The existing panels are not private holdouts.
The audit is not a non-forgetting guarantee. Real paired model outputs with
trusted stop metadata, fixed decode budget, whole strict/normalized and
group-aware retention are necessary before claiming improvements. Do not accept
the first atom alone as a production evaluation criterion.
