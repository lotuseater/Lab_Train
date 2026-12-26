# Civil evidence composition • Ukrainian / English • 26 December 2026

**Candidate only; not admitted for training or blind evaluation.** Author:
ChatGPT (current session, civil language data track). Original synthetic
civilian, everyday and scientific scenes; no external quotations or actual
personal records. No military, force, targeting or operational decision tasks.
No existing bank was modified; no run requested.

## Question and design

The goal is general-language comprehension of multiple reports about a
specific proposition, time and entity, not a probability calculation or
formal values-engine task. Respect equal dignity, equal evidentiary standards,
and individual rather than group responsibility (choir, registration,
volunteer). This is not an exhaustive ethical curriculum.

Four **evidence states**, not truth of the world:

- supported: at least one active relevant original observation supports the
  queried claim, with none opposing it;
- refuted: at least one such observation opposes it, with none supporting it;
- unknown: neither, e.g. insufficient scope, unobserved state, an intention, or
  a withdrawn report without replacement;
- conflicting: plausible relevant reports of both signs remain unresolved.

These are qualitative states under the stated fictional evidence, not
calibrated probabilities or rules for ranking real witnesses. A report is not
necessarily true. Multiple retellings of an observation do not constitute
independent evidence. Corrections withdraw an earlier statement by that
source, not independent contrary observations. Distinguish observation time
from report time; no implicit persistence. Negative evidence has an explicit
inspection or individual record, rather than missing data.

The author wrote all stories, alternatives, questions, translations and
explanations in cases.txt. Every group has four contrastive worlds (one per
state), two natural question forms in each language. Declension, active/passive
constructions and negation are included, not separately controlled for every
group. Three groups (locker, sign, meter) have a strict same-bag-of-words
supported/refuted pair made by changing time/entity bindings. Other group
contrasts are semantic alternatives, not necessarily single-word edits.
No generated mass-paraphrase expansion.

| split | independent groups | worlds | bilingual rows |
|---|---:|---:|---:|
| train | 7 | 28 | 112 |
| dev | 4 | 16 | 64 |
| test | 4 | 16 | 64 |
| total | 15 | 60 | 240 |

All contrasts, question paraphrases and translations stay together. Source
root IDs are local to a fictional world group; templates are authored
question families, not shared formatting. The mechanical ID check does not
prove abstract semantic/template independence: the three minimal-binding
families deliberately share a reasoning mechanism but use different stories
and wording. Public test is a regression/diagnostic split, never a secret
benchmark; the first pilot's shortcut results were inspected before adding
the three minimal pairs. Future held confirmation requires newly authored
groups by a different writer, not further tuning on this test.

## Use and limitations

Only prompt is input at inference; response is the training target. In
particular label, active_origins, source_roots, mechanism, group_id,
template_id and case_id are metadata, never prompt or other model inputs.
Do not concatenate all row fields. Only train is eligible for a future
training proposal; dev/test are diagnostics and must not enter replay.
The four-valued oracle is a check of the manually annotated relevant active
source roots, not an independent parser of natural language. Bilingual
semantic naturalness and label alignment were self-reviewed by the author;
there is no human second-rater acceptance. The limited evidence annotations
do not provide a complete timestamp/provenance graph or exact confidence.
Rows are not sampled natural-world data. Author model is not an independent
label assessor. The public tests do not establish transfer or model retention.

## Reproduce

From this directory in Python 3 (stdlib):
    python3 -B -m unittest -v test_audit
    python3 -B build_audit.py --check

Six regression tests passed locally: label oracle, duplicate origin rejection,
wrong label, split leakage, duplicate prompt, same-bag pairs and full audit.
AUDIT.json contains file SHA-256, exact normalized duplicate check, split
identity disjointness, max cross-split word 5-gram Jaccard, and simple
train-only baselines. The full-prompt unigram and surface feature baselines
are intentionally not "passed": test unigram UK 13/32, EN 20/32 (chance 8/32);
surface features 14/32 in both. Question-only 8/32 in both. Held groups,
not correlated rows, are the independent units (only four test groups).
At least one member of each equal-bag opposite-label pair must be wrong for
a deterministic bag classifier. Do not use headline accuracy as a learning
claim. Further cue-balanced cases and independent review are required
before training admission.

## Comparison with existing bank (bounded)

OVERLAP.json records exact normalized prompt and word 5-gram Jaccard
comparison against all 7,208 rows of nine selected files at Lab_Train
main 9e0cef73b32b1a7bb6968c9a355533b1c7466245; each retrieved payload's Git
blob identity was independently reproduced locally. See OVERLAP-SOURCES.tsv
for path mapping and hashes. No exact prompt pair or shared word 5-gram
was found by this check. Reproduce by downloading the pinned source files
using the names in the manifest and running overlap.py on those files.
This is NOT a repository-wide deduplication or a semantic-equivalence
proof; e.g. full earlier training exports and all compressed ethics train
files are outside the check. Mechanisms intentionally overlap prior general
reasoning research, but stories are created anew.

## Next decision

Retain versioned diagnostic candidate and prohibit automatic replay
admission. Next: blind second-writer review and additional varied
label-flipping pairs to reduce unigram and length/negation cues; compare
against exact prompts of the chosen replay pack before admission.
For any later learning experiment: equal supervised-token dose, same
starting checkpoint and data split, replay control, per-label confusion,
paired counterfactual accuracy, language parity and answer-only scores on
an independent ordinary-language retention panel before/after. No GPU
claim or training outcome is made.
