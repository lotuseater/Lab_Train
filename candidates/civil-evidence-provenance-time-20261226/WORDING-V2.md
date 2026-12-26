# Opt-in wording v2 for the frozen #171 civilian evidence corpus

Motivation: board 3484 reported a blind **model** review (three Claude sessions,
not a human review): 576/576 held label/count agreement and at least 159/576
rows flagged for misleading record language. The template could "withdraw a
finding" from an uninspected field, refer to an unobserved field as an active
finding, or describe record reassignment as swapping two findings even when
one was an absence of assessment.

The original stories.tsv, generator, inverse checker, score and gzip files
remain frozen. V2 is a paired alternative view, not an independent dataset
or additional train rows. It changes only the two correction lines. All 24
group/language templates are authored with neutral record-state wording:

* The corrected field contains no current finding, without presupposing one
  existed earlier; other **entries** remain unchanged.
* Swap entire B entries, including an explicit not-checked/no-observation
  marker if present. The third entry remains unchanged.

This preserves the state transition of #171 even when no finding was present.
It does not turn a lack of observation into a negative observation. Replay
events, receipt time, source provenance, question phrasing, answers, IDs and
group split stay identical. At the early cutoff the later messages remain
visible but are not part of the evidence yet.

## Reproduce and audit

    python wording_v2.py
    python -m unittest -v
    python wording_v2.py --output /new/separate/path

The last command writes a **new** directory outside this frozen corpus,
including a revision marker. It refuses an existing output directory. Only
the prompt changes. V2 intentionally reuses original IDs for paired
comparison; never mix variants as independent samples or train on the held
splits. The repo includes the compact revision templates and verifier, not
duplicate generated rows.

WORDING-V2-SOURCES.tsv pins six original source/data blobs to
2a56e3f201b17705877b94a8c2a5fb7b41a00e14; bytes are checked before audit.
The original and revised prompt are inverse-decoded; the full scope mapping
and independently replayed evidence signs, labels and roots for all three
fields at both cutoffs agree. The original scorer/inverse checker also
checks every revised row with the replacement templates. This is a
template-level logical equivalence check, not unrestricted text interpretation.

## Recorded results

19/19 unittest cases (15 original including root-score tests; 4 new). 2,304
rows with exactly two amended lines each, 2,304 identical non-prompt records,
13,824 all-field/cutoff signature comparisons. Every one of 96
language/question/cutoff strata retains label balance (six per label), identical
word bags and character bags across its 24 prompts. Unique normalized v2
prompts 2,304. Optional output byte-for-byte deterministic. Original source
blobs verified unchanged.

| Scope condition | Train | Dev | Test |
|---|---:|---:|---:|
| A target initially unknown | 344 | 176 | 208 |
| A untouched entries include unknown | 808 | 400 | 368 |
| B swapped pair includes unknown | 744 | 392 | 392 |
| B untouched third entry unknown | 408 | 184 | 184 |

These are logical slot conditions, not counts of independent linguistic
defects. They overlap across conditions and repeat variants. The 208/576
held target-unknown count is not directly comparable with the model review's
159/576 lower-bound language flags; the latter included multiple concerns.
We do not claim model/human confirmation of v2 naturalness. Earlier v1 model
results remain attributed to v1; use explicit paired revision evaluation
rather than silently substituting v2. Three held story groups only.
