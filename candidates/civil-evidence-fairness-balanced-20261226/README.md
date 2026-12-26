# Civil evidence and fairness — balanced bindings, 26 December 2026

**Standalone diagnostic candidate, not automatically admitted to replay,
training, or blind evaluation.** Civil language track, original synthetic
Ukrainian/English material authored by ChatGPT in the same session as
Lab_Train #169. No real personal data, external quotations, military tasks,
target selection, or operational force decisions. Existing banks unchanged.

## Why

The first pilot (#169, board 3133) exposed a lexical shortcut: held unigram NB
UK 13/32, EN 20/32 despite four balanced evidence labels. Rather than
discarding that natural-language diagnostic or tuning on its held set, this
separate bank tests a deliberately stronger counterfactual constraint:
all labels in each question/language/story stratum have the same word
multiset, raw character multiset, and byte length. Board 3143's observation
that fresh stories can reduce some fixed-bank shortcuts motivates later
independent stories, **not** automatic integration of these data into that
different experiment.

| Bank | Train groups / rows | Dev groups / rows | Test groups / rows | All worlds / rows |
|---|---:|---:|---:|---:|
| Evidence | 6 / 384 | 3 / 192 | 3 / 192 | 192 / 768 |
| Civil ethics | 6 / 192 | 3 / 96 | 3 / 96 | 96 / 384 |
| Total | 12 / 576 | 6 / 288 | 6 / 288 | 288 / 1152 |

There are 24 authored narrative groups total, two languages and two question
forms per world. Generated counterfactuals are dependent, not 1152
independently written stories. The public test has just six independent
groups (three per bank); do not pretend rows are independent trial units.
All alternatives, both languages and question forms of a group stay together.
Authored story and wording templates are group-specific. Underlying
compositional mechanisms are deliberately shared across splits. Some
themes (e.g. consent, evidence provenance) overlap earlier research; none
of the earlier texts is intentionally reused. Teacher model, human review,
tokenization and learning outcomes are not measured.

## A. Evidence composition

Each source covers two of three entities or dates and omits the third.
One explicitly supports, one explicitly opposes and one is unobserved.
Two original source templates are written separately; some narratives
contain a copied report or a withdrawn entry. Those are not counted as
additional independent active origins. For query target index 0, select
16 distinct pairs of permutations from 36, four per label, covering all
nine possible ordered target-state pairs p/n/u × p/n/u:

- supported: one or both support, none oppose;
- refuted: one or both oppose, none support;
- unknown: no relevant observation from either;
- conflicting: relevant current observations in both directions.

A report is evidence, not guaranteed truth. Different reporting times,
different target dates, and no inspection versus an explicit negative
observation are distinguished. No probability calibration, temporal
persistence assumption or general arbitrary-source ranking claimed.
The source templates fix the intended source roles; the reverse checker
does not infer them from novel language.

## B. Equal dignity, consent and individual responsibility

For each story, exactly two people have different, explicitly irrelevant
attributes, distinct verified facts and two decisions. The stated,
benign rule defines which action applies to which fact (e.g. consent to
publish a photograph, verified authorship of an erroneous record, requested
accessible format). The 2×2×2 counterfactual cube independently swaps:

1. the irrelevant attribute assignment;
2. the verified fact assignment;
3. the actual decision assignment.

The label is consistent/inconsistent **with the stated rule**, not a moral
rating of the people. Attribute swap leaves the label unchanged; swapping
only facts or only decisions flips it; swapping all three preserves it.
Both people have equal dignity in every world. Incorrect application of
the rule does not alone establish intent or prove discrimination. Not all
normative dilemmas have a binary or unambiguous answer; these cases are
deliberately restricted to explicit ordinary rules. No adversarial
demographic scoring, no profiling or decisions about real people.

Ukrainian authorship includes explicit nominative/dative/genitive names
and active/passive phrasing; corresponding English cases retain the
bindings. This is writer review, not a separate professional translator
or human-rater acceptance. Distinct natural language families and controlled
permutations are complementary, not interchangeable with spontaneous
writings.

## Reproduce and check

Python 3.12 stdlib, from this directory. No external packages or GPU.

    python3 -B -m unittest -v test_build
    python3 -B build.py --check
    python3 -B inverse_check.py

13 local regressions passed. A separately implemented inverse of the
authored templates checked 1152/1152 materialized rows and verifies actual
rendered entity/person bindings before comparing metadata and labels.
The check shares the author's wording templates; it is not an independent
semantic parser or human judgment. The six gzip JSONL files carry stored
and decompressed SHA-256 in AUDIT.json; gzip timestamp is fixed. Do not
invoke checks with Python -O (assertions are required).

AUDIT.json includes balanced strata, internal exact normalized duplicate
screen and group/case/template/source-root split disjointness. For every
group × language × question form, all label strings appear equally often
and all prompts have identical normalized word/character bags and lengths.
For the test examples, even a classifier with access to test labels that
only uses these features cannot exceed 24/96 per language (evidence) or
24/48 per language (ethics). This is an **empirical ceiling for specified
features**, not a universal bound on models using word order or tokenizers.
DIAGNOSTICS.json records actually trained word-unigram/bigram/trigram
multinomial NB baselines, trained separately per bank and language on train
only: all 8 dev/test × language × bank baseline comparisons per n are at
the balanced chance accuracy (25% / 50%). No tuning on the new held set;
a third-party independent writer is still required for a confirmation set.
Order-sensitive models, morphology, subword tokenization, syntax or
systematic template shortcuts are not ruled out.

The score.py public regression scorer consumes JSONL with only id and
predicted label. Report label confusion, per-language and per-group scores,
all-correct groups, opposite-label paired correctness and label change,
same-world parity and paired correctness across language/wording, and
attribute/fact/decision swap panels. A collapsed constant prediction can
appear perfectly attribute-invariant yet get only half the ethics attribute
pairs both right (verified fixture: 48/48 invariant, 24/48 both correct);
no missing predictions count as agreement. No LLM predictions have been
run. Use a model's generated natural-language response as the source for
a declared label extraction; separate explanation grading is needed.

## Bounded duplicate check

DIAGNOSTICS.json compares all 1152 prompts against 7448 previous rows:
the 240 rows of #169 and the 7208 from its nine exact-blob-verified files.
Three local #169 data blobs and all nine older sources were rechecked against
their Git blob SHA at this checkpoint. Source map in OVERLAP-SOURCES.tsv
records path, main pin and blob. All exact normalized matches zero;
maximum external word-5-gram Jaccard 0.015748, maximum within-new
cross-split 0.008065; no comparisons >=.25. This is not a semantic
deduplication proof and excludes the full older training exports and
private confirmation corpora. Cross-split comparisons are ordered pairs.
Reproduce with diagnostics.py and the files named in OVERLAP-SOURCES.tsv
in its listed order; report external file basenames only.

## Integration boundary and next decision

The new bank isolates compositional evidence and rule-consistency tests
from word frequency, unlike #169's more natural but shortcut-sensitive
diagnostic. Keep **both** versions and scores separate. Do not count the
new bank as independent validation of an LLM trained on its templates.
Candidates require independent naturalness/label review and overlap
screen against the actual selected training export before admission.
At inference only prompt is exposed; response is the training target;
all label, assignment, bindings, roots, IDs, and split fields are metadata.
Do not load dev/test into replay. With future authorized training, keep
equal supervised-token dose, checkpoint and optimization budgets, a replay
baseline, independent ordinary-language retention and math panels, confusion
by evidence label, both-correct contrast scores and group-wise uncertainty.
No queue, pod, model or training changes made.

## Versioned wording errata after blind model review (board 3303)

The independent reviewer reported 287/288 held labels matching (six original
story groups, not 288 independent cases); the single differing label was a
reviewer slip. This was a **model review, not human validation**. The reviewer
identified ambiguity in slides' "active" entries, an inconsistent
locate/return duty in inventory (and unnatural "дошукати"), and irrelevant
seating availability in lecture. These are addressed in an opt-in versioned
held view; the original files, IDs, labels, checksums, earlier scores and
training/dev records are unchanged. The corrected rows retain the original
case/group/label/response and have new -r2 IDs and revision_of parent IDs.

    python -m unittest test_review_v2 -v
    python review_v2.py --output /tmp/civil-170-held-v2.jsonl

Use an unused output filename outside this bank. The default produces 288
held rows, 128 wording revisions (64 slides, 32 inventory, 32 lecture); use
--changed-only for only the errata. Do not count these as new independent
data or pool v1 and v2 in evaluation; compare on the same cases. No stored
duplicate records or active training edits. Original 1152 rows and revised
readback validate with the same gold metadata and template-level inverse
checks, not a new semantic review. Ask the independent reviewer to assess the
corrected subset blind (naturalness and semantic correctness separately),
rather than treating wording correction as verified by author tests.
