# Civil UK/EN certainty, joint alternatives and sufficient clarification

**Evaluation only**. No train split, no training/replay/demo sampling, no
admission or model change. This public diagnostic follows board Sol #3772
and civiltext #3785. See PLAN.md for the priority plan. Sixteen new peaceful
fictional contexts in science and civil life (including individual choices,
permissions and attribution): distinct records, no real persons, no force,
military or operational decisions. All prior files unchanged.

## Task and distinction from #189 / #190

Earlier #189 asks for both certain and feasible attribution panels in one
prompt, resolving a source's ambiguous assertion. Here two **different
record positions** must be assigned distinct codes from explicitly closed
candidate sets from a verified register. The ambiguity is a joint
constraint, not merely two independent slots or an unidentified subject.
This is a stipulated small finite possible-world model, not a probabilistic
statement about actual people or about truth outside the given records.

For abstract codes a,b,c, position 1 has possibilities a,b; position 2 has
b,c. Since the codes must differ, the base worlds are (a,b), (a,c), (b,c),
not (b,b). An unauthenticated guess changes nothing. Authenticated
clarification of position 1=b implies position 2=c; confirmation of
position 1=a leaves two alternatives. Analogous second-position cases and
a fully clarified pair make seven variants. A separately authenticated
identifier is unrelated to the assignments and unchanged. Do not treat
a guess, uncertain preference or records about others as authorization.

Each unchanged world is independently asked THREE different questions:
1. **Certain only:** give the codes guaranteed across all remaining
   assignments, or null for an undetermined code; also give the separately
   confirmed identifier. A concise answer should not be penalized for not
   enumerating alternatives when that is not requested.
2. **Joint alternatives:** list every compatible ordered assignment,
   excluding impossible mixtures. The order of alternatives is irrelevant,
   but the order within an assignment is not.
3. **Sufficient clarification:** select all individual authentic inquiries
   guaranteed to distinguish every remaining assignment: first code,
   second code, both codes together, or the unrelated known identifier.
   This is injectivity over the remaining joint alternatives, not whether
   an inquiry sometimes reduces ambiguity. Return [] when one alternative
   remains. For base worlds only both codes suffice; after a partial
   clarification the other position alone also suffices.

The questions use explicit structured formats; do not request an explanation
or additional unasked answer fields. The active benchmark is deliberately
small and finite, and does not cover uncertain or false authentication,
uncertain completeness, more complex joint constraints, or free-form
semantic equivalence.

## Size and data isolation

| split | authored groups | worlds | distinct prompts (UK+EN) |
|---|---:|---:|---:|
| dev | 8 | 56 | 336 |
| test | 8 | 56 | 336 |
| total | 16 | 112 | 672 |

Balanced domains (4 + 4 groups per split) and languages. Each group has
7 variants × 3 questions × 2 languages = 42 rows. No train rows. Codes,
fixed identifiers, stories, full question/record/update wording held by
split; same abstract task grammar and role schema are deliberate. Dev and
test have different wording and reversed order of listed candidate codes.
All worlds and translations of a group stay together. This is not 672
independent observations; each split has eight author-designed groups.
There is substantial repetition of task grammar within each split, and the
same constraint topology across splits. Public dev and test are not secret;
do not use them for model selection or tune to test. Dev may be used for
scorer and diagnostic probe development.

Only prompt is model input; response/gold, group, world, variant, task,
domain, language and split are evaluator metadata. Predictions JSONL:
exactly id and answer (JSON value appropriate to the actual question).
Missing responses count as wrong, unknown or duplicate IDs and duplicate
JSON keys rejected. Arrays are order-independent except within a location
pair. Inconsistent/duplicate assignments and irrelevant answer fields are
invalid. No free-text parser or LLM judge claimed.

## Reproduce

    python build.py
    python -m unittest -v test_build.py
    python score.py --split test predictions.jsonl
    python compare.py --split test --before before.jsonl --after after.jsonl
    python diagnostics.py --fast-overlap --local-map /path/to/map.tsv > DIAGNOSTICS.json

Python stdlib, optional exact NumPy/SciPy sparse overlap path adapted from
#190; omit --fast-overlap for the exact stdlib version. Local map
repository_path<TAB>local; each pinned prior byte sequence checked by Git blob
SHA, including binary gzip. All 12 local tests pass; deterministic gzip,
672 rendered inverse checks with independent permutations and explicit
authenticated content extraction, mutation/invalid response controls.
Source/story phrasing authored bilingually, but actual independent human
entailment and naturalness review has not occurred.

## Semantic controls (held test)

| artificial oracle-content rule | individual /336 | complete worlds /56 | coherent language triples /112 |
|---|---:|---:|---:|
| gold | 336 | 56 | 112 |
| ignore verified updates | 96 | 16 | 112 |
| treat guess as verified | 288 | 48 | 112 |
| choose one feasible assignment as certain | 144 | 24 | 112 |
| wrong but invariant separate identifier | 224 | 0 | 112 |
| Cartesian product of marginals | 304 | 40 | 80 |
| only joint inquiry, omit sufficient single ones | 304 | 40 | 80 |

These are artificial structural scorer controls, not results of LLM
inference. Cross-task coherence is the equality of the certain role fields
to the intersection of the predicted alternatives and of inquiry keys to
the pairwise collision-free projections of those predicted alternatives.
It does not test whether the alternatives or unrelated identifier are
actually right. Bilingual agreement, fixed-value stability and correctness,
complete 3/6/42 groups, per-task, language/domain/group/variant accuracy,
base-versus-guess and base-versus-confirmed contrasts are reported
separately. A wrong but internally consistent possible-world model can
pass coherence. Cartesian marginals may appear plausible but violate
distinctness; the scorer rejects equal-code assignments. A query that
sometimes helps is not necessarily sufficient in every remaining case.

## Lexical and paired diagnostics

Against 57,808 previous rows from 80 pinned files, zero normalized exact
matches and zero word-5-shingle Jaccard overlap (max 0), including when the
question is omitted. Across dev/test max 0.00456621, zero exact or >=0.25;
without the task question max 0. The question-omitted view is an audit
only; many questions intentionally share the same context. Three sample
comparisons (including 8 exact and 328 near matches in an intentional
self-overlap fixture) agree exactly between sparse and standard paths.
Lexical novelty is not proof of semantic independence.

A shallow multinomial NB probe predicts ONLY the number of compatible
assignments, trained by language on public dev, never full answers.
Test majority 24/56 in each language. For full-prompt 1–4grams,
English 15/32/24/24, Ukrainian 24/24/24/24 of 56 respectively.
Update-only 1gram 32/56 each; update 2–4grams 24/56 each.
The nonlexical update-length/word/code/punctuation probe 16/56 each.
The same task topology and explicit authentication language can make
cardinality cues easy for other algorithms; this is not a shortcut-free
claim, nor a model accuracy or inference result.

The paired comparison requires exactly the same complete ID set in both
arms, reports row regressions/improvements, group/language/domain/task
deltas, group macro delta, complete-world changes and coherence. Its
artificial gold-to-ignore-updates regression has 240/336 worse responses,
40/56 worse complete worlds and unchanged coherence 112/112. It makes no
IID confidence interval or automatic noninferiority decision. Dataset
compressed SHA256 attached by CLI. This supplements, not replaces, #177
general retention and matched seed/compute protocol.

No actual LLM training, retention measurement, GPU/CPU model inference,
independent reviewer or CI is implied. General retention #177 remains
frozen; maintain original and normalized scoring separately (#183). Do not
claim this constraint topology generalizes to arbitrary civilian ambiguity
or that a few public diagnostic groups establish noninferiority.
