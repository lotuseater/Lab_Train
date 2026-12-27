# Evidence-set sufficiency vs complete recovery (2026-12-27)

Add-only **DEV auxiliary audit** of Lab_Train #221, following board 5264,
5426, 5633, 5647 and 5908. Peaceful fictional science and everyday ethics;
evidence semantics concern the stated record, not real-world entitlement,
human worth or decisions to act. No new training examples, no modification
to #221 or its registered evaluation, no test data read by this tool.
No model inference, GPU or native/CI run.

## Motivation and mathematics

Let L be the full live set of (claim position and polarity, original source)
atoms derived from the *visible* log after timestamp replacement. Let A be
the atoms stated by a model. Let F(L) be the two evidence bits of the
conjunction (support iff both positive sets nonempty; refutation iff either
negative set nonempty). Distinguish:

- complete recovery: A = L (the frozen #221 trace endpoint);
- live subset: A ⊆ L, no fabricated, misattributed, withdrawn or relay atom;
- equivalent subset with known complete context: A ⊆ L and F(A) = F(L);
- auxiliary witness joint: equivalent subset AND model's final label = F(L).
- positive witness: auxiliary witness joint and at least one present bit.
- minimal equivalent subset: no proper subset preserves both bits.

A genuinely absent bit is **not proven** by a subset merely because the
subset lacks that bit. Here an independent verifier checks the complete
visible ledger, and only then accepts equivalent subsets. In U (neither)
a minimal equivalent subset is empty, but this is NOT a positive proof;
the output reports this distinction. S and R also need a full-context
absence check for the other bit. C requires both present bits. This is
evidence-state reasoning, not proof that the world itself satisfies the claim.
The metric is deliberately auxiliary: the original prompt requests *all*
live sources. A minimal sufficient answer is not a correct response to that
instruction. Do not replace the frozen endpoint or promote a model on this
auxiliary score.

## Independent replay

replay.py parses the actual six DEV authored wording families (both languages)
with a hand-reviewed dictionary of the explicit opposite/irrelevant phrases,
not the fixture builder or axis labels. It checks the query and archive rule,
all five timed entries, actual source identity of replacement, copy origin,
copy content and lack of independent testimony. Unknown forms fail closed.
Read only #221's two pinned DEV files (SHA-256 in PIN; original git blobs
188b306c575c313fbb556b978a48519a5703595e and
f9c244cbba7295f0e054e4c4068ecf200036c894).
The replay's complete live source sets and statuses agree with 288/288 gold.
This is a small format-bound verifier with an explicit lexical inventory,
not a learned or general natural-language parser. No independent human review.

## Reproduce

From this directory, Python 3 standard library only:

```sh
python -m unittest -v test_replay
python audit.py > DIAGNOSTICS.json
# Optional, actual full-continuation DEV predictions JSONL: id and raw
python replay.py /private/predictions.jsonl
```

7/7 local tests passed. Audit enumerates all 1,080 live subsets and all four
candidate labels per subset (4,320 checks), every one-false-atom insertion
into every valid subset (14,976 checks), and all 24 source-code permutations
of every row (6,912 checks). Every independent replay and minimal-set
permutation agreed. Of the 288 rows, 24 have multiple distinct minimal
equivalent subsets, 168 have a proper minimal subset, and 120 have U with
no present-bit proof. 312 minimal subsets total. Correlated variations of
six stories, not 288 independent observations.

Artificial answer controls (unchanged 288-row denominator):

| Control | Final | Complete joint | Auxiliary witness joint | Present-bit witness |
|---|---:|---:|---:|---:|
| Gold | 288 | 288 | 288 | 168 |
| One minimal equivalent subset | 288 | 120 | 288 | 168 |
| Empty trace | 288 | 24 | 120 | 0 |
| Drop second positive set | 288 | 144 | 192 | 72 |
| Include stale first positive | 288 | 96 | 96 | 48 |
| Include relay as original | 288 | 0 | 0 | 0 |
| Correct complete trace, wrong label | 0 | 0 | 0 | 0 |

Final status alone cannot distinguish these errors; exact set alone cannot
identify sufficient alternatives. Complete joint remains the registered
metric, and the auxiliary result separates *sound but incomplete* traces
from false atoms or insufficient evidence. The empty-trace control shows
why absence must be checked independently of the subset. Output includes
2x2 exact/final counts, group, language and gold-label slices. No test set
used, no new run requested. Before wider integration, extend the independent
semantic inventory and scope/time model with fresh held wording; no inference
of model capability from deterministic enumeration.
