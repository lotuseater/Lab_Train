# Civil UK/EN compatibility-graph closure: diagnostic only

Response to Hope board #3823 after #191. **Evaluation-only public
diagnostic**; no train split, no replay/demo sampling, no model selection
or training admission. Previous #191 remains immutable as a useful
fixed-topology regression. The 360 general retention rows and v2 scorer
are unchanged. No real persons, operational/military/force or targeting
uses. Sixteen new fictional peaceful archive, science and civil-life
contexts; codes describe settings, formats or other record categories,
not human worth, permission or identity. An unresolved code is not a
basis for attributing responsibility, authorship or consent.

## Formal task

Three record positions each have one code selected from the stated
candidate list. Reuse of a code across positions is explicitly permitted.
The verified archive supplies three exhaustive pair-compatibility
relations R12, R13, R23. A feasible world is an ordered triple in their
natural join, with any authenticated single/pair code constraints
applied. No other assumptions, probabilities, or actual-world certainty
are implied. A guess from somebody without the record does not restrict
the join. The empty join is inconsistent *relative to the stipulated
verified information*, not merely uncertainty.

Each unchanged world gets three separately prompted questions:
- certain-only: status (inconsistent/unique/multiple), the common code
  for each position or null when not determined/no feasible assignment,
  plus a separately confirmed identifier unaffected by other constraints;
- alternatives: every feasible ordered triple, [] for an empty join;
- sufficient clarification: all single or combined position inquiries
  whose projections are injective on the feasible triples; fixed
  identifier never distinguishes alternatives. If zero or one world,
  return [] according to the stated format (not a claim of resolution).

Answers remain independent; a correct certain-only answer needs no
unsolicited list of alternatives. The stable fact persists even when
other verified constraints are inconsistent.

## Structural holdout and splits

Sixteen authored bilingual stories (8 scientific, 8 civil; balanced in
each split). Two graph variants per story, identical candidate sets,
same edge counts for EACH of the three pair relations; exactly one
relation changes (either a single edge replacement or degree-preserving
2-switch). The two graphs differ in feasible base assignments. Four of
the eight test story pairs have equal base cardinalities. Graphs selected
deterministically by select_graphs.py according to prespecified design
criteria, not model performance. Canonical encoding enumerates all
slot permutations and independent local candidate permutations, so no
isomorphism under this stronger reindexing across splits. **All 32 graph
topologies have distinct canonical encodings**, 16 dev and 16 test,
including 8 test graphs of the same (2,2,2) size as dev. The other 8 test
graphs use (2,2,3), (2,3,3), (3,3,3). This permits reporting size-held
and size-extrapolation strata separately; not a universal graph benchmark.

Eight observation variants: base, unsupported guess, authentic first
low/high code, authentic second low code, authentic third high code,
authentic first+second low/low or high/high pair. Same observations across
graph twins. Each graph has 8 worlds, 3 tasks, 2 languages.

| split | stories | topologies | worlds | rows |
|---|---:|---:|---:|---:|
| dev | 8 | 16 | 128 | 768 |
| test | 8 | 16 | 128 | 768 |
| total | 16 | 32 | 256 | 1536 |

Source contexts, codes, fixed identifiers, full templates and graph
canonical classes split-isolated; task schema and join concept shared.
Dev pair lists in ascending order, test lists and candidate names
reversed. All related worlds and translations of a story share the split.
Eight held story groups, not 768 independent examples. Test has 33
inconsistent, 40 unique, 55 multiple worlds; 91 worlds permit repeated
codes. Feasible-set sizes 0–9. Four larger-size held story groups,
not enough for population-level claims.

Only prompt is model input; all fields such as ID, variant, graph, size,
gold, response and group are evaluator metadata or targets. Provide
predictions JSONL id/answer. No free-text parser or LLM judge. Missing
counts as wrong, duplicate/unknown IDs or JSON keys rejected, arrays
order-invariant except within triples. All 11 local tests passed,
including 1536 rendered inverse checks (independent join of actual pair
lines, no graph or variant metadata to derive the answer), mutations of
only the changed relation, same-size and topology isolation, deterministic
gzip. This is author self-review, not independent bilingual validation.

    python select_graphs.py
    python build.py
    python -m unittest -v test_build.py
    python score.py --split test predictions.jsonl
    python compare.py --split test --before before.jsonl --after after.jsonl
    python diagnostics.py --fast-overlap --local-map /path/to/map.tsv > DIAGNOSTICS.json

Stdlib Python 3; optional exact NumPy/SciPy sparse overlap path adapted
from #190/#191. Local-map header repository_path<TAB>local. Verify all
82 prior pinned file blobs by SHA. Exact normalized duplicates zero
across splits or 58,480 selected prior rows. Word-5-shingle Jaccard
maximum across splits .013937 (without question 0) and against prior
.031746 (without question .015), zero at threshold .25. Lexical checks
do not prove semantic novelty or validate naturalness. Two exact sample
comparisons of sparse and stdlib paths agreed (including 8 exact and
382 threshold-near self-overlap matches in an intentional fixture).

## Preflight controls (test; artificial, not LLM predictions)

| oracle-content or metadata rule | individual /768 | complete worlds /128 | coherent triples /256 | changed graph pairs both right /238 |
|---|---:|---:|---:|---:|
| gold | 768 | 128 | 256 | 238 |
| dev majority variant table, ignoring graph | 150 | 15 | 256 | 0 |
| always use graph 0 | 530 | 77 | 256 | 0 |
| ignore relation 2,3 | 454 | 56 | 256 | 60 |
| Cartesian product of gold-set marginals | 654 | 92 | 256 | 156 |
| choose one feasible alternative | 438 | 73 | 256 | 68 |
| ignore authenticated updates | 288 | 44 | 256 | 88 |

Variant table gets variant metadata and story code mapping; dev-only modal
whole slot-index triple set for each of 8 variants, ties deterministic. It
scores 310/768 on dev, 150/768 on held (100/384 same size, 50/384 larger
size). Not a prompt-only heuristic or evidence of LLM performance. Other
controls are deliberately wrong rules with gold context/constraints. All
can form coherent answers; coherence only checks internal projection
and intersection of predicted alternatives, not their truth. Report
certainty/status, alternatives and clarification independently, exact
world and graph-pair correctness, bilingual/observation contrast and
per-size. Complete paired score requires exact IDs for both arms; report
descriptive group deltas (8 groups) without row-IID confidence claims.
Synthetic gold-to-ignore-graph regression: 238 worse rows, 51 worse worlds
despite identical coherence.

Of 384 held graph twin question pairs, 238 change full target, 146 do
not. 240/384 have identical character and word-unigram multisets (including
degree-preserving switches and some edge replacements); 140 of these
change target. On these disjoint pairs any deterministic word-bag-only
or character-bag-only full predictor can get at most 628/768 rows.
No pairs match word 2–4-gram multisets; not a proof against ordered,
position, topology or other shortcuts. Explicit pair lists and finite
schema make this a constrained reasoning diagnostic, not spontaneous
natural language. Further independent topologies (including more roles,
unrestricted source uncertainty, implicit relations and genuine human
paraphrases) and human bilingual validation remain necessary.
No actual training, retention measurement, external CI or independent
human review.
