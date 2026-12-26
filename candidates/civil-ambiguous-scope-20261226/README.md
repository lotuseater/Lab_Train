# Civil evidence under ambiguous query scope (Ukrainian / English)

Separate synthetic diagnostic/training-data candidate, NOT admitted to
training. Original peaceful classroom, everyday, scientific and civil
ethics dialogues. No real personal records, military subjects, application
of force or operational decisions. All earlier corpora remain unchanged.

## What is new?

Earlier four-state evidence and provenance banks assume a specified
proposition/scope. Here, two subjects share a name, date-independent
shorthand or title; the question can identify the first, the second,
or neither uniquely. Two independent primary observers each attempt a
scoped observation; a third report explicitly only relays one witness.
The scientific examples specify fixed objects, photos or observation
dates; consent/preferences refer to the same individual recorded
answers, not later changes in wishes. A complete checked negative is
distinct from a missing relevant observation. The state of **evidence**
does not establish real-world truth.

For each possible queried subject, apply four qualitative states:
supported (positive without negative), refuted (negative without
positive), unknown (neither), conflicting (both). Then retain both
possible scopes if the question refers ambiguously. A question may have
ambiguous reference even when its evidence status is the same for both
possible subjects. If the scope-specific states differ, report both;
the ambiguity is not itself conflicting evidence about a single scope.
If the question asks about an individual preference or consent, never
transfer another person's answer or infer consent from an unknown record.
These are evidence assessment exercises, not general moral decisions.

The answer has exact scope labels and possible-label set, scope ambiguity
and whether the evidence label itself is underdetermined. The two
ambiguity booleans are deliberately different. For example, two
possible scopes with reports of supported and refuted respectively
yield the set {supported, refuted}, not the state conflicting for
either scope. Two unknown subjects still have ambiguous reference but
a single possible state, unknown.

## Size and split

| Split | Independent story groups | Worlds | UK/EN rows |
|---|---:|---:|---:|
| train | 8 | 128 | 768 |
| dev | 4 | 64 | 384 |
| test | 4 | 64 | 384 |
| total | 16 | 256 | 1536 |

Eight science and eight civil ethics story groups, balanced by domain
within each split. One complete 4 x 4 factorial of paired scope states
per group (16 worlds). For each state choose a deterministic compatible
pair of primary signs (positive, explicit negative or unobserved);
the same allocation is used for both languages. Not exhaustive over
all primary sign assignments. Each identical dialogue has three queries:
one ambiguously named scope, one explicit first and one explicit second.
The source, world and all queries/translations stay in one split. No
exact context/witness/relay/question templates are shared across splits;
the high-level task grammar and explicit common instructions are shared.
One story group, not one generated row, is the independent authored
unit. Public test is diagnostic, not a secret blind evaluation.

Only prompt is model input. All other fields, including opaque hashed
example and case IDs, signs, scope_names, query type, group, response
and gold answers, are evaluator metadata or training targets, never
model input. Do not concatenate them into the prompt. Do not count
public tests or older revisions as training rows. The generated
response gives civil principles only, not decisions based on protected
characteristics or group membership.

## Reproduction and quality

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/local-map.tsv > DIAGNOSTICS.json

Standard library Python 3. Deterministic gzip mtime=0. The overlap map
has repository_path<TAB>local, with the 32 pinned paths in
OVERLAP-SOURCES.tsv; actual prior bytes must match their Git blob hashes.
All 14 local tests passed, including template-aware inverse interpretation
of all 1536 rendered prompts, a relevant observation mutation, split
and template isolation, full factorial and bilingual/query consistency,
strict scoring and repeatable data bytes. This is an author self-review
and implementation consistency check, not independent human linguistic
annotation. Source clauses are handcrafted in both languages, but repeated
in factorial worlds and reused across the two observers within each group.

Against 17,104 selected prior prompts from 32 checked files: 0 normalized
exact matches, 0 word-5-gram Jaccard >= .25; max .0130435. Within current
cross-split comparison: 0 exact, 0 at threshold, max .222689; removing
only the common final instruction gives cross-split max .0339806 and
prior max .0168539. This is scoped lexical comparison, not a proof of
semantic independence across the whole repository.

## Scoring

    python score.py predictions.jsonl --split test

JSONL prediction object fields:
id, scope_labels (map of "1" and/or "2" in narrative subject order),
possible_labels (unique array of qualitative states), scope_ambiguous
(boolean), label_underdetermined (boolean). A prediction must be internally
consistent; invalid/missing predictions are scored wrong, unknown IDs and
duplicate JSON keys/IDs raise errors. Order of label array is immaterial.
Report exact possible labels, exact scope map, both ambiguity flags and
full exact, by query/domain/language/story; all three queries for a
given dialogue and both languages for a given question. Explicit scopes
have one map entry. The scorer is structured, not free-text semantic grading.

Held test: 256 explicit query rows, 128 ambiguous query rows; ambiguous
states agree in 32 rows, diverge in 96 (75% of vague queries).
The four explicit labels each have 64 rows. Across both explicit and
vague queries, each singleton possible-label set occurs 72 times,
each unordered different-label pair occurs 16 times (majority 18.75%).

Actual CPU diagnostic controls (not model results):
- Gold oracle 384/384 full, 128/128 all-three-query worlds.
- Deliberate collapse to first scope, and deliberate pooling across scopes,
  each use gold for explicit questions. Each gets 288/384 full but
  0/96 divergent ambiguous rows; 32/32 same-state ambiguous rows and
  32/128 all-three-query worlds. Both are gold-dependent structural
  controls, not implementable prompt-only models.
- Train-only Laplace-smoothed multinomial word n-gram classifiers (one
  per language, empirical class priors, prompt-only features) predict
  possible label sets, NOT full structured answers. Test 1/2/3-gram
  exact possible-set 148/384, 111/384, 95/384; 0/96 divergent ambiguous
  rows for each, all-three-query possible-set exact 25/128, 15/128, 12/128.
  These particular shortcuts are not sufficient, but other shortcuts
  may exist; unigrams' marginal scores exceed majority.

## Limitations and retention

Only four test story groups; generated variants highly dependent.
The questions deliberately state that the colloquial reference can be
ambiguous in context and the common instruction asks to consider it.
Natural unconstrained dialogue, implicit ambiguity, polysemy, source
reliability weighting, dynamic preference revision and additional
scope alternatives are not covered. This is not real-world verification
of consent or an exhaustive ethics dataset. Distinct native-speaking
human review and independent blind model review are not established.
Keep separate from the active training manifest. Before any training,
use independent general bilingual, math and reasoning retention controls
at matched budgets (#177/#179) and an independently authored nonpublic
test. No model training, retention benefit, CI or admission claimed.
