# Civil partial-record revision (Ukrainian / English)

Independent synthetic civilian candidate dated 2026-12-26. Scientific and
ordinary civil examples only: visible traits, classroom observations, individual
participation, authorship, stated preferences and consent. No real persons or
incidents. Candidate only; never automatically add its held splits to training.

## Distinct task

This complements #171 (scoped withdrawal, identifier exchange, receipt cutoff)
and #181 (historical correction vs later observation). Here A's **compound
report** has two separate findings, X and Y; B independently reports on each
of the same original situation. A's later message supplies a revised, opposite
finding for just one target field. In one version it expressly patches only
that field and retains the rest of A's earlier report. In the other it expressly
replaces A's whole report, leaving only the newly supplied field. The
unmentioned field in the replacement is unknown *from A*, not negative.
B's two findings are not altered. An unchanged forward of the original
A report arrives last and supplies no independent observation.

The prompt includes the X/Y mapping; A/B denote the two primary authors in
order of their initial reports. The target and scope are explicitly written in
ordinary language, but correctly extracting them is not sufficient: the answer
must bind new evidence to the correct field and retain or remove only A's
appropriate roots. For each field, positive roots only = supported, negative
only = refuted, neither = unknown, both = conflicting. These are qualitative
evidence states under stipulated report provenance, not true world states,
calibrated probabilities, permission or individual moral worth. Separate
questions of consent must never be collapsed; missing information is not assent.

## Design and storage

| Split | Story groups | Families | Worlds | Rows |
|---|---:|---:|---:|---:|
| train | 8 | 144 | 576 | 2304 |
| dev | 4 | 72 | 288 | 1152 |
| test | 4 | 72 | 288 | 1152 |
| total | 16 | 288 | 1152 | 4608 |

Eight science and eight ethics groups; 32 independently authored language
templates (translations paired by story). Within each group:
2 original A sign combinations (p/n or n/p) × 3 × 3 B signs × two target
fields × two revision scopes. Each world is rendered in two languages and
two question phrasings. A family contains four worlds (both scopes and targets).
For a fixed family, language and wording, only the amendment line changes.
For a scope contrast, the targeted finding is identical; the effect on the
other field differs. For a target contrast, the scope remains fixed, while
the targeted clause and its revised polarity change. Across groups there are
varying natural nouns, inflections, negation, grammatical voice and report
phrases; these are not independently randomized syntax factors.

Group, authors, actual field identifiers, context, report and update templates,
questions and principle text are disjoint across splits within each language.
Common instruction, X/Y notation, A/B order and the broad grammar are shared.
There are 4 independent held story groups, not 1152 independently sampled
examples. The six deterministic gzip files partition by split and language;
read both languages of a split together for the full paired scorer.
Only `prompt` is model input. `response` is a localized answer; all metadata
(including IDs, signs, group, case and family ID and gold fields) is excluded
from model inputs. Maintain whole-group split; test is a published diagnostic
and must not be tuned on or mixed into training.

## Reproduction and score

Python 3, standard library only:

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/local.tsv > DIAGNOSTICS.json
    python score.py predictions.jsonl --split test

Local map: two tab-separated columns with header repository_path/local, mapping
each path in OVERLAP-SOURCES.tsv to a local file. Git blob hashes verified
against the pinned main of Lab_Train before comparing.

Predictions: JSONL with ID, mode (patch/replace), target (X/Y), and states X/Y.
Example shape (not a particular data row):

```json
{"id":"<row ID>","mode":"replace","target":"X","X":{"label":"supported","for_roots":["A"],"against_roots":[]},"Y":{"label":"unknown","for_roots":[],"against_roots":[]}}
```

The scorer compares mode, target, both field labels and roots separately;
target and other field labels/roots, full exact; paired full/label/root scores
for scope, target, bilingual, wording, and scope-pairs with same versus changed
label pairs. Root arrays are unordered and valid unique A/B IDs, with
disjoint signs. Invalid or missing predictions score incorrect; malformed
JSON, duplicate keys, duplicate/unexpected IDs fail. Score structured answers
separately from natural-language response quality.

## Recorded checks

15/15 local unit tests; inverse template recognition reconstructs all 4608
prompts, including initially reported findings, copied text, target, amendment
scope and ledger; mutation checks and deterministic rebuild of six gzip files.
Exact rendered prompt uniqueness, all pairs confined to one split. Cross-split
and against 20,944 rows from 38 selected hash-verified prior files: zero exact
normalized duplicates, zero word-five-gram Jaccard >= .25. Maximum within
cross-split .24545 with common instructions, .01775 without; prior .01807,
.01333 without new common instructions. This screen is bounded lexical
comparison, not a semantic proof or exhaustive repository deduplication.

Held-out structural controls (all 1152 rows, 576 scope pairs):

| Control | Correct target roots | Correct other roots | Both labels | Full | Both scope-pair members full |
|---|---:|---:|---:|---:|---:|
| Gold | 1152 | 1152 | 1152 | 1152 | 576 |
| Always retain other field | 1152 | 576 | 768 | 576 | 0 |
| Always drop other field | 1152 | 576 | 768 | 576 | 0 |
| Bind to wrong target | 0 | 0 | 64 | 0 | 0 |

These diagnostics use gold initial signs and supply correct explicit mode/target
metadata; their errors concern the *application* of revision, not extraction
performance. Both scope variants change other-field A provenance in all 576
pairs, but only 384 change the joint label pair. The remaining 192 retain
both labels despite different roots. Label-only metrics can miss mistakes.

Prompt-only train-fitted language-specific Laplace multinomial NB with empirical
priors, word n-grams:

| n | Both field labels | Both scope-pair labels | Both target-pair labels | Scope mode | Target |
|---|---:|---:|---:|---:|---:|
| 1 | 244/1152 | 58/576 | 16/576 | 850/1152 | 585/1152 |
| 2 | 257/1152 | 67/576 | 20/576 | 864/1152 | 570/1152 |
| 3 | 228/1152 | 74/576 | 2/576 | 720/1152 | 576/1152 |

Most frequent label pair: 192/1152. Surface cues identify the revision scope
much better than the composite label pair. Scope type alone is not an adequate
learning metric. Full details by split and strata are in DIAGNOSTICS.json.

Limitations: synthetic authored templates, common grammar, small held group
count; A always starts with opposite polarities and the selected finding is
always flipped (never corrected to unknown); reports presented in fixed
order. No unknown/unknown outcome under this construction. These are logic and
lexical tests, not naturalness adjudication, model fit, or memory-retention
measurements. Human bilingual blind review should assess alternative plausible
readings, active/passive forms, case/negation and local consistency. Compare
general skills before/after learning on a separate evaluation before promotion.
