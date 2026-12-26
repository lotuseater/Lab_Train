# Civil bilingual general-skill retention control — public diagnostics only

**Evaluation-only** companion to the civilian evidence/ethics candidates
(#169–172, #174, #176). No record in this directory may be sampled for
training, replay, or prompt demonstrations in an evaluation. No training
manifest is changed. Authors: civiltext ChatGPT session; synthetic everyday
and science examples, no real individual records or military content.

## Design

Thirty original bilingual story families in five general skill categories:
arithmetic (6), time and schedules (6), reference tracking (6),
interpretation of simple scientific measurements (6), ordinary language
and grammatical/semantic inference (6). Each contains a base, a changed
relevant condition with a changed answer, and a changed irrelevant detail
with an invariant answer. Two question formulations and two languages
per world. There are exactly 3 story groups per skill in each split:
15 dev families, 15 test families, 180 rows per split (360 total).
Both languages, worlds, and phrasings of any story are kept together.
There is deliberately **no train split**. These are not secret held-out data:
the public test must not be used for tuning, and a new independently authored
nonpublic suite is needed for confirmatory evaluation.

Only prompt is input. The id, expected answer, aliases, skill, group, world,
question index and language tags are scoring metadata. Ask for the concise
answer as specified; the exact scorer is not a free-text semantic grader.
Answers have explicit accepted variants; case, apostrophe variants, whitespace
and terminal punctuation are normalized. No substring/numeric-value guessing.
For example, "17:05" is not treated as "17:50"; a long answer with a correct
number embedded may fail. The source templates and answer keys are manually
authored in both languages, not external excerpts. Language naturalness was
self-reviewed; no independent human or independent model review established.

## Reproduce

    python build.py
    python -m unittest -v
    python diagnostics.py --local-map /path/to/map.tsv > DIAGNOSTICS.json

The map uses repository_path<TAB>local, with 30 paths from OVERLAP-SOURCES.tsv.
Bytes are checked against the recorded Git blob SHA. Gzip is deterministic.
The independent, template-aware answer extraction in inverse_check.py checks
all 360 actual rendered prompts, not just metadata; it includes fixed-template
arithmetic/time computations, comparison of measurements, and explicit relation/
exception extraction. This is an implementation/answer consistency check, not
independent linguistic annotation or general NLP. A relevant-content mutation
is included in tests. 14/14 local tests passed.

Scope of lexical overlap: 16,744 prior prompts from 30 pinned files including
all earlier civil candidates and selected related older sets. No normalized
exact duplicates, no word-5-gram Jaccard >= .25; maximum prior 0, cross-split
.028169. This does not establish semantic independence from all prior data.
Prompt-only first-number and last-number heuristics were 0/180 in each split;
always-yes/no 4/180 and 8/180 dev, both 0/180 test (test has no yes/no question).
These are deliberately weak, predeclared controls, not proof of no shortcuts.
An accepted answer occurs literally in the context in 80/180 dev and 108/180
test; copying relevant text is a legitimate skill in many reference tasks.

## Scoring and retention protocol

JSONL predictions contain only id and answer (string).
Score one complete arm or two complete arms:

    python score.py --split test --before before.jsonl
    python score.py --split test --before before.jsonl --after after.jsonl

Unknown, duplicate, or incomplete IDs are errors. Metrics: exact short-answer
accuracy, per-story and per-skill/language/world accuracy, group macro,
both-correct base/changed and base/irrelevant pairs, bilingual and wording
pairs, improved/regressed rows, group-level deltas, and a fixed-seed percentile
bootstrap over story-group deltas (5000 resamples; descriptive, not a
population-level confidence guarantee on these 15 authored groups).

Gold-answer synthetic oracle is 180/180 for either split. A deliberately
stale base-answer oracle scores 120/180, changed both-correct 0/60 and
irrelevant both-correct 60/60; simulated gold-to-stale comparison regresses
60 rows, group-macro delta −1/3. These are **scorer controls, not model outputs**.

For real experiments use three arms; compare the starting checkpoint against
specialized training and a general-text-only training control that begins at
the same checkpoint, with equal actual nonpadding training-token count,
optimizer updates, initialization, training hyperparameters and seed. Use the
same tokenizer, prompt wrapper, deterministic decoding policy, context/output
budgets, and evaluation data. Do not silently truncate prompts or responses.
Run multiple matched seeds separately, report per-seed group-level deltas
and the between-arm difference; no automatic decision from a public panel.
In addition, evaluate the separately held evidence/ethics task suites and a
larger independently prepared general-language/math/logic control, not just
this diagnostic. Set noninferiority margins before running; do not tune on
the public test or use these rows for training.

    python protocol.py manifest.json

Manifest keys: eval (split, dataset_sha256 of the actual gzip, tokenizer_sha256,
prompt_wrapper_sha256, decoding_config_sha256, max_input_tokens, max_new_tokens),
arms with exactly before/specialized/general. Each arm must declare checkpoint,
receipt (actual external receipt reference), eval (same full object),
input_truncated and output_truncated (both zero), training_tokens,
optimizer_updates (zero additional for before), predictions (relative path),
predictions_sha256. Trained arms also specify parent_checkpoint, seed,
training_config_sha256 (same hyperparameters, excluding data), training_data_sha256
(different actual data). The protocol verifies files/digests, paired coverage and
declared matched budgets, plus checks distinct checkpoint identifiers. It cannot
authenticate the truth of supplied receipts or prove datasets exclude this
panel; verify these against the actual experiment artifacts separately. Reports
specialized vs before, general vs before, specialized vs general. No receipt
or model run supplied here; regression, noninferiority, actual memory retention
and training benefit are unknown.

## Limitations

Only 15 independent groups per split, synthetic manually written group-local
templates and finite exact aliases. Several tasks are intentionally easy;
scope is ordinary comprehension, not a standardized evaluation of broad
language/mathematics/scientific ability. Public results may be contaminated;
do not count variants as independent samples. No automatic admission into
any training program, no GPU/LLM experiments or human-quality certification.

## Operation and literal-answer strata (Sol review, board 3413)

`operations.tsv` is a new manual story-level rubric, not learned from any
model prediction. Each story is assigned an operation and an answer mode.
Explicit retrieval means an answer relation is directly stated in a clause
(e.g. the named exception or explicitly affirmed object); derived means an
arithmetic/time computation, comparison, reference binding/ellipsis/transfer
tracking, or pragmatic/grammatical/logical inference is necessary under the
authored question. This is an intentionally limited, debatable rubric, not a
psychometric distinction or independent human annotation. Even retrieval
requires understanding the question. A derived answer may appear literally
in the text; conversely an explicitly stated answer may need inflection.

The scorer reports successes/rows and distinct groups by operation, answer
mode, lexical literal presence (any accepted alias in context, never question)
and their cross-tab; world-pair accuracy by operation and answer mode;
group-macro deltas by operation and answer mode. Counts of groups for lexical
strata can overlap. The existing aggregate scores and prediction format remain.
Three additional regression tests passed (17/17 total). The two gzip files
and all row IDs remain unchanged.

| Split | Explicit retrieval | Derived with literal alias | Derived without literal alias |
|---|---:|---:|---:|
| dev | 12 rows / 1 group | 68 / 6 | 100 / 9 |
| test | 36 rows / 3 groups | 72 / 6 | 72 / 6 |

Gold-dependent literal oracle (NOT a model or a valid prompt-only shortcut)
gets 108/180 held test, 36/36 explicit and 72/144 derived. Its derived
group-macro difference from gold is -0.50; explicit is 0. Thus literal
presence and semantic derivation are not equivalent, even in this bounded
panel. Small unequal strata are descriptive only; avoid tuning on this
public test. See updated DIAGNOSTICS.json, and use independent blind
authored panels for final retention conclusions.
