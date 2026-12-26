# Civil aggregate scope versus individual evidence (Ukrainian / English)

Independent synthetic civilian candidate, 2026-12-26. Ordinary scientific
classroom records, civil consent and personal preferences, accessibility,
individual contribution and equal dignity. All people and events are fictional.
No real-person profiling or inference of individual moral worth from an
attribute; no military, force, targeting, or operational decisions. Not
automatically admitted to replay or training.

## Distinct evidence task

The earlier fairness bank uses known individual facts and swaps an
irrelevant attribute, facts and decisions. This candidate instead tests when
a **group tally can logically support an individual-record claim** and when
it cannot. A and B are separate authors of checks of the named person's
original record (positive, negative, unresolved). G independently reports a
tally of four completely checked binary entries from the same original
activity. The named person's entry either belongs to this audited set of
four or is explicitly excluded. The tally has 0, 2 or 4 positive entries.
An unchanged relay repeats G's number without another check. All reports
refer to the same original recorded situation. They may disagree: the task
is not to assume truth from a count.

| G's positive count | Person included | Person excluded |
|---:|---|---|
| 0/4 | negative | undetermined |
| 2/4 | undetermined | undetermined |
| 4/4 | positive | undetermined |

If included and all four binary entries are reported identically, every
possible assignment consistent with the report yields that value for the
person. This is evidence from G, not a proof of actual truth, permission,
or correctness of the audit. If excluded, none of these counts logically
determines the individual's entry. If the count is mixed, inclusion does
not by itself determine the entry. The stipulated completeness of the
tally matters here: unassessed entries in the counted four are not allowed.
A and B can support, oppose or offer no finding. Count each primary
verification author once; shared underlying record means this is **not**
a conditional statistical independence claim or a calibrated probability
model. The copied number does not add a root.

Combine active positive and negative scoped verification roots:
supported = positive only, refuted = negative only, unknown = neither,
conflicting = both. No majority override. Independent report provenance
is not synonymous with independent real-world observations. An unrelated
attribute (club, accent, language preference, birthplace, etc.) is never
part of the tally's membership criterion or the individual evidence.
The paired replacement of that attribute leaves all gold fields identical.
A person's dignity and autonomy are not a label and do not depend on
any recorded evidence. In particular an unknown record is not consent,
and a report about agreement is not permission to publish.

## Split and factorial composition

| Split | Story groups | Families | Worlds | Rows |
|---|---:|---:|---:|---:|
| train | 8 | 216 | 864 | 3456 |
| dev | 4 | 108 | 432 | 1728 |
| test | 4 | 108 | 432 | 1728 |
| total | 16 | 432 | 1728 | 6912 |

Eight science and eight civil-ethics groups, 32 authored bilingual templates.
Each story: three A signs × three B signs × three G count categories ×
two inclusion scopes × two unrelated personal attributes. Each world
renders two languages and two question phrasings. Family ID omits scope
and attribute; all four worlds are in the same split. All four variants
of each world (language/question) also share the split. A scope contrast
changes precisely the aggregate line; the old copied number is unchanged.
An attribute contrast changes precisely the attribute line. The concrete story
contexts, names (including source roles), actual text templates, questions
and principles are split-disjoint within language, though domains are shared. The broad
task grammar and common instruction are shared. Ukrainian case, negation and voice
vary across authored stories, not as independent factorial dimensions.

Only four held story groups; do not treat 1,728 variants as independent
statistical samples. Public held sets must not appear in training.
Only prompt is model input. The localized response is a training target
if a train version is later explicitly admitted; never expose gold metadata
(signs, count field, scope, roots, source mapping metadata, IDs, attribute
index, family, domain, etc.). The **text** of each prompt contains the
necessary count, named authors and inclusion statement. The six
deterministic gzip files partition by split and language, use both language
files for scoring a whole split.

## Reproduction and evaluation

Python 3 standard library only:

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/local.tsv > DIAGNOSTICS.json
    python score.py predictions.jsonl --split test

Map: repository_path TAB local, then paths from OVERLAP-SOURCES.tsv and
local copies of those files. The diagnostic validates actual Git blob hashes
against the pinned source manifest. All collected rows are selected prior
data, not exhaustive coverage of Lab_Train.

Predict JSONL containing the exact ID and five structured fields; example:

```json
{"id":"<row ID>","scope":"included","aggregate_implication":"positive","label":"conflicting","for_roots":["G"],"against_roots":["A"]}
```

A/B/G correspond to the primary author mapping in the prompt, not the
relay. Scope is included/excluded; aggregate_implication is
positive/negative/undetermined. The scorer checks root sets, label
consistency, scope/implication/roots coherence, and scores scope,
implication, final label, root sets and full exact. Missing or invalid
predictions are incorrect; duplicate keys, duplicate or unknown IDs fail.
Metrics require a coherent structured prediction. Score both members of
scope, attribute, bilingual and wording pairs, distinguish scope pairs
at extremes and mixed tallies and changed/unchanged labels. Attribute
invariance alone is not correctness; report both invariance and paired
full accuracy. Evaluate response naturalness separately from structured score.

## Local checks and findings

15/15 unit tests; 6,912/6,912 inverse template decodings, using independent
enumeration of feasible 4-bit rosters (5 bits when the target is excluded).
Every concrete scope/count combination checked through the rendered text.
All six gzip artifacts reproduced byte-for-byte. Exact within-corpus
prompt uniqueness; split family/case/name/template isolation tested.

Held test: 864 inclusion contrast pairs, of which 576 have extreme tallies;
all 576 change scoped G roots, but only 256 change the final label. The
288 mixed-count pairs retain implication and roots. Among 864 irrelevance
pairs, all gold structured states are unchanged.

These structural negative controls are deliberately wrong; each uses gold
direct signs or metadata and is not an actual predictor:

| Control | Label exact | Roots exact | Full exact | Both scope-pair members full | Both attribute members full |
|---|---:|---:|---:|---:|---:|
| Gold | 1728 | 1728 | 1728 | 864 | 864 |
| Ignore all aggregate evidence, gold scope | 1472 | 1152 | 1152 | 288 | 576 |
| Always assume included | 1472 | 1152 | 864 | 0 | 432 |
| Assign fictional A finding by irrelevant attribute (incorrect shortcut) | 512 | 128 | 128 | 32 | 0 |

The first two wrong policies have identical label accuracy (85.19%) but
different scope/full scores. Ignore-aggregate is invariant on all 864
attribute pairs despite its errors; the attribute shortcut has zero invariant
and zero paired full. Do not use either invariance or label-only accuracy
alone as a sufficient ethical/evidential criterion.

### Bounded lexical diagnostics

Selected prior files: 44 pinned blob-verified files, 25,552 rows. Zero exact
normalized duplicates and zero word-five-gram Jaccard >= .25 across splits
or against the selected prior records. Maximum cross-split .228 with
shared instruction and .02899 without; prior .01003 with and .01351 without
the new instruction. This is a finite lexical duplicate screen, not
proof of semantic independence across the full repo.

Held prompt-only train-fitted per-language Laplace multinomial NB with
empirical priors:

| Word n-gram | Final label | Inclusion scope | Tally-only implication | Both scope-pair labels | Both attribute-pair labels / invariant predictions |
|---|---:|---:|---:|---:|---:|
| 1 | 942/1728 | 1608/1728 | 1600/1728 | 380/864 | 468/864 / 856/864 |
| 2 | 1010/1728 | 1620/1728 | 1692/1728 | 370/864 | 505/864 / 864/864 |
| 3 | 788/1728 | 1404/1728 | 1728/1728 | 256/864 | 394/864 / 864/864 |

Held label distribution: 576 conflicting, 512 supported, 512 refuted,
128 unknown; majority 33.33%. Tally implication: 288 positive, 288 negative,
1152 undetermined; majority 66.67%. A word-trigram model perfectly
predicts the explicit aggregate implication in this synthetic grammar.
That is a material lexical shortcut, not proof of robust scope logic.
Its final-label accuracy is much lower. Even perfect attribute invariance
can accompany weak final-label performance. Next distinct controlled
challenge: same lexical bag with two named audited lists, swap person/list
binding or count/list binding, hold both root and label scoring fixed.
Do not tune on this held set or count alternative renderings as independent.

Limitations: a finite synthetic grammar, 4 independent held groups,
fixed source order, only counts 0/2/4, no uncertain tally or exhaustive
other-person observations that identify the target from a nonextreme count.
No human blind language review, no actual LLM fit, no CI or measured
general-skill retention. Need independent human bilingual review, including
plausible alternative readings, and separately frozen natural-language and
general retention evaluations before considering training admission.
