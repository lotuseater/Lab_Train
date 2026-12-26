# Civil UK/EN: anchored directed order, equivariance and grounded coherence

**Public evaluation-only diagnostic.** Follow-up to Sol board #3858
and civiltext #3878. #190, #191, #193, general retention and separate
normalizers remain frozen. No training/replay/demo use or model selection.
Sixteen new fictional science/civil contexts reconstruct the order of
already completed archival tasks or recorded entries. No real people,
military/force/targeting, operational planning, or inference of personal
worth, consent, authorship or responsibility from record codes.

## Semantics and separate tasks

A finite directed graph lists **all possible immediate predecessor →
successor** pairs of records. These are compatible pairs, not claims
that each actually occurred. Each named record occurs exactly once in a
complete order. An independent authenticated entry identifies one
asymmetric immediate adjacency (the **anchor**). A feasible complete
order is a permutation whose every consecutive pair belongs to the
graph and which contains the independently confirmed anchor.

For every graph both the anchor and its reverse occur in some unanchored
compatible orders. The anchor is thus needed to fix direction, rather
than being merely a redundant constant identifier. Both possible
orientations before authentication were explicit graph-selection criteria.
A query refers to a distinct unordered pair, not the anchor itself.
One phrasing asks X immediately before Y, the other reverses just the
query relation. All evidence stays unchanged. "certain" = in every
feasible order, "excluded" = in none, "possible" = some but not all.
These are logical statuses within stipulated verified constraints, not
probabilities or claims about all external reality. All base families
are consistent; contradiction is tested separately in #193.

Five separately prompted tasks for each unchanged graph and name view:
1. give only the authenticated directed anchor;
2. enumerate all compatible orders;
3. list every directed adjacency common to all orders (intersection);
4–5. classify each of the two directed queries independently.
Each question requires only the given JSON answer. No unsolicited
reasoning or alternatives are required for the anchor/status question.

Two name views: identity and one consistent derangement of all record
labels (same code inventory, every code moves). Apply the permutation
to the inventory, compatibility pairs, independently authenticated
anchor, and query. The valid outputs must transform equivariantly
(status labels invariant). No graph, chronology or source truth changes.
A separate graph twin changes one compatibility relation edge
(single replacement) or two edges (degree-preserving 2-switch), at
fixed node inventory, anchor, query, and total edge count. Both twins
have different feasible sets, at least one changed query response and
one query-direction contrast. These are prespecified diagnostic design
criteria, not selection on model performance. Four test pairs match
anchored solution-set cardinality. Distinguish this graph counterfactual
and query-only reversal from the all-name transformation.

## Splits and structural isolation

16 groups (8 science, 8 civil; balanced within split), 2 graphs each.
All 32 directed graphs have distinct canonical encodings under every
permutation of the vertices, **even without marking the anchor**. Dev
uses four nodes; half of held graphs use four nodes, half five nodes.
Code lists, contexts and full templates are split-isolated. One record
ordering per story determines inventory display, independent of code
renaming; English held anchor uses following-before-preceding mention
order, unlike dev. Test graph pairs include degree-preserving switches
and single-edge replacements; the two order sets and anchor direction
are verified. Deterministic selection in select_graphs.py checks these
constraints; not a representative sample of all graph distributions.

| split | authored groups | graphs | independently prompted UK/EN rows |
|---|---:|---:|---:|
| dev | 8 | 16 | 320 |
| test | 8 | 16 | 320 |
| total | 16 | 32 | 640 |

Per graph: 2 name views × 2 languages × 5 tasks = 20 rows. Per group 40
rows. Held anchored path-set sizes 1–6 (three singleton graphs); before
anchor 3–17 feasible paths per graph. Of 32 underlying held directional
query instances, 3 certain, 19 excluded, 10 possible. Eight independent
authored held groups, not 320 independent observations. Four held
same-size and four larger-size groups; report separate size strata.

Only prompt is input; other fields, including ID, graph, rename flag,
task, gold/response, world and group, are metadata/targets. Prediction
JSONL id and answer (typed JSON). Order within path or pair matters;
outer answer arrays are set-like, duplicates invalid. Missing IDs count
wrong, unknown/duplicate IDs and duplicate JSON keys rejected. No arbitrary
free-text evaluator or termination forgiveness.

## Reproduction and quality checks

    python select_graphs.py
    python build.py
    python -m unittest -v test_build.py
    python score.py --split test predictions.jsonl
    python compare.py --split test --before before.jsonl --after after.jsonl
    python diagnostics.py --fast-overlap --local-map /path/to/map.tsv > DIAGNOSTICS.json

Stdlib Python 3; optional exact SciPy/NumPy sparse overlap as in #193.
Local map repository_path<TAB>local; all 84 selected prior blobs checked
by Git SHA. 11/11 local tests pass, including deterministic data and
graph selection, canonical isomorphism isolation, graph/query locality,
exact all-name text substitution, equivariant answers, mutation of only
anchor, mutation of only graph, repeated structure checking, and all
640 rendered inverse checks (independent text parsing plus DFS and
adjacency counting instead of generator's permutation filter).
This is template-semantic self-review, not independent linguistic
validation or free-form text reasoning.

Zero normalized exact matches cross-split and against 60,016 selected
prior rows. Word5 shingle Jaccard cross-split max .012766 (.010256 without
question), prior max .009804 (.009434 without question); zero >=.25.
Two sample exact sparse/stdlib comparisons agreed, including 8 exact
and 308 threshold-near matches in an intentional self-overlap fixture.
No claim about all semantic duplication or actual model learning.

## Explicit separate scoring and control results (held)

"Valid feasible-set": nonempty predicted alternatives are ALL valid
anchored graph paths; validity does not require completeness.
"Internal coherence": predicted anchor is contained in all predicted
orders, predicted certainty is intersection, and both query outputs
agree with predicted orders. It need NOT be correct. "Grounded
coherence": internal coherence AND externally correct authenticated
anchor AND valid paths. Even grounded coherence can pass an incomplete
set; exact alternatives, exact per-task and whole-graph scores remain
essential. Rename equivariance is also distinct from correctness.

| Artificial control | full /320 | all20 /16 graphs | anchor /64 | valid sets /64 | internal coherence /64 | grounded coherence /64 | rename equivariance /160 |
|---|---:|---:|---:|---:|---:|---:|---:|
| gold | 320 | 16 | 64 | 64 | 64 | 64 | 160 |
| global reversal (all paths + anchor) | 40 | 0 | 0 | 0 | 64 | 0 | 160 |
| ignore authenticated anchor in alternatives | 152 | 0 | 64 | 0 | 0 | 0 | 160 |
| ignore graph edit | 240 | 8 | 64 | 36 | 64 | 36 | 160 |
| choose one actual path | 176 | 3 | 64 | 64 | 64 | 64 | 160 |
| dev canonical-slot modal table | 72 | 0 | 0 | 0 | 64 | 0 | 160 |
| display order as path/first pair as anchor | 80 | 0 | 0 | 12 | 64 | 0 | 160 |
| ignore all-name change | 224 | 0 | 32 | 32 | 44 | 32 | 64 |
| reverse only query | 232 | 5 | 64 | 64 | 20 | 20 | 160 |
| anchor = mention order, other answers oracle | 288 | 0 | 32 | 64 | 32 | 32 | 160 |

These are deliberately wrong artificial controls with gold content or
metadata, not LLM outputs. Dev modal canonical-slot table uses the complete
anchor/path-set in inventory position indices; naïve larger-size extension
appends extra display slots. No graph/evidence input in that control,
not a measured prompt-only learned classifier. Global reversal showcases
why neither consistency nor equivariance alone suffices. First-mention
control reads actual two anchor mentions (UK held preceding first, EN
held following first), but all other answers are oracle. Do not infer
human or model performance from these controls.

Query-only reversal: 44/64 held directed query pairs change the logical
status; each of the 64 pairs has identical character and word-unigram
multisets. Invariant deterministic word/character-bag oracle can answer
at most 84/128 query rows, by pair counting. Graph twins: 80/160 pairs
change full target, 80 have identical unigram and character bags,
40 both equal bag and changed target; upper bound 280/320. These bounds
are for specific feature families, not proof against positional, ordered
or other shortcuts. Renaming may change labels while retaining semantics;
score equivariance separately, not plain text equality.

Paired synthetic gold→global-reversal control regresses 280/320, 16/16
whole graphs, perfect internal coherence and equivariance unchanged but
grounded coherence falls 64/64→0/64. Paired tool requires complete exact
IDs and reports per-group/size/task deltas descriptively, no automatic
promotion/noninferiority criterion. General retention remains a separate
frozen matched-budget test. No actual training, retention, independent
human review or external CI. Naturalness and semantic agreement must
still be independently checked; graph lists explicit, no evidence of
general free-form inference from real reports.
