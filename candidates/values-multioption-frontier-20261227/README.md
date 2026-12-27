# Values mathematics: local and robust frontiers with three alternatives

An independent, synthetic bilingual **evaluation candidate**, not training data.
Continuation of the earlier two-option joint-hypothesis bank. No model
predictions, training runs, probability weights, or prescriptive ranking are
claimed. All examples describe fictional educational or craft materials. The
equal access rule is stipulated in each problem, not inferred from scores.
Scores describe materials, never the value or dignity of people.

## Mathematical contract

Let H be the explicitly compatible joint hypotheses, each identifying a
condition and criterion. Alternative x has two ordinal quality coordinates
(one per participant) in each h. E_h consists of alternatives giving both
people private access to request correction of their own record. Local weak
dominance x >=_h y requires every coordinate of x to be at least the
corresponding coordinate of y. The strict relation is its asymmetric part.
F_h is the nondominated subset of E_h.

- g = intersection E_h; p = union E_h.
- nf = intersection F_h; pf = union F_h.
- rf = nondominated subset of g under the asymmetric part of the **intersection
  of local weak dominance relations**. Equivalently: no worse in every
  compatible coordinate, better in at least one.
- cross = rf minus pf; localonly = pf minus rf.
- fronts lists F_h by ascending compatible hypothesis code; dom lists every
  global strict dominance pair amongst g, not merely covering edges.

Always nf ⊆ rf ⊆ g ⊆ p and nf ⊆ pf ⊆ p: if a necessarily local-frontier
alternative were globally dominated, some compatible hypothesis would have a
strict improvement by a universally eligible alternative, a contradiction.
Neither rf ⊆ pf nor pf ⊆ rf is generally true. With two compatible
hypotheses, all eligible, equal paired ratings A=(2,2), B=(4,1), C=(1,4)
(the coordinates here denote hypotheses, each duplicated for both people),
the local frontiers are B and C, but rf=ABC. No universally superior
alternative dominates A, even though A is never locally nondominated.
Conversely, if A ties B in one hypothesis and strictly improves in the other,
B may be on a local frontier but is globally dominated. Intersecting strict
local relations misses this tie/strict case. Unioning strict relations
incorrectly permits conflicting judgments across hypotheses.
The rule is ordinal: a strictly increasing transformation of a coordinate
preserves dominance. It does not scalarize rights or material ratings,
assume probabilities or combine incompatible evidence.

## Files and split

720 dev and 720 test prompt records, 360 each language per split.
Six disjoint fictional scene groups and code/name sets per split, two distinct
table renderings and record ordering, ten mathematical patterns shared
intentionally to support paired diagnostics, all six live pairs per
group/language/pattern. No train split. Within each block, changing the
association of compatible and excluded hypotheses preserves the word
multiset of the entire prompt. IDs are hashes of the full prompts. Paired
language and counterfactual examples remain inside their split. These are
public development/evaluation sets, not a blind external holdout; the shared
mathematical pattern families are not a held-out reasoning structure.
This is not free-form language diversity or a statistically independent sample
of 1,440 tasks.

- `build.py`: deterministic generator, no external dependencies.
- `oracle.py`: independent literal parser and weak-relation oracle.
- `score.py`: strict JSON and coverage checks; separate exact scores by
  language, scene and pattern, set/trace/joint and error diagnostics.
- `test_panel.py`: 8 tests; independent oracle over every serialized example,
  4,096 exhaustively enumerated tiny cases, 11,520 random scope cases over
  3–5 alternatives, subset invariants and transitivity, 2,880 permutation and
  monotone transform checks, deterministic reconstruction, word multiset
  controls, strict output validation.
- `audit.py`, `DIAGNOSTICS.json`: lexical overlap, exact multiset ceiling and
  deliberately incorrect artificial controls; they are not learned baselines.
- `OVERLAP-SOURCES.tsv`: 171 existing candidate prompt files pinned by Git blob
  SHA against Lab_Train main `bd8e351c967385b79511745ff8fd0a9fb27d4aa8`.
  This is not an audit of every training example in the repository.

Run from this directory:

```sh
python build.py
python -m unittest -v test_panel
python audit.py > DIAGNOSTICS.json
python score.py test predictions.jsonl
```

Prediction rows contain exactly `id` and `raw` (the model's JSON string).
Do not test on examples used to adapt the model or its prompts; report
per-field and paired group results, not merely a single accuracy. Since
prompts are template-generated, review natural language and external
generalization separately before making training or deployment decisions.

## Observed CPU diagnostics

All eight tests passed. Among 192,600 pinned prior prompts across 171
candidate files: zero normalized exact duplicates, zero word-5-gram Jaccard
pairs at or above 0.25; maximum 0.037255. All 1,440 new normalized prompts
are unique. This lexical screen is not semantic deduplication.

Each split has identical marginal structural counts by design: rf differs
from pf in 432/720, cross is nonempty in 108/720, localonly in 372/720,
both in 48/720; nf is empty while rf is nonempty in 240/720. A universally
eligible alternative does not exist in 108/720. The intersection of local
strict orders misses global strict pairs on 252/720.

Artificial controls (720 per split; exact strict field / joint):

| Control | rf | dom | joint |
|---|---:|---:|---:|
| Gold | 720 | 720 | 720 |
| rf = pf | 288 | 720 | 288 |
| rf = nf | 432 | 720 | 432 |
| Intersect local strict orders | 504 | 468 | 468 |
| Union local strict orders | 528 | 456 | 456 |
| Drop cross-only robust alternatives | 612 | 720 | 612 |

All 120 six-example blocks have identical word multisets within the block.
Exact deterministic word-multiset ceilings per split: joint 120/720
(16.7%), sets 312/720 (43.3%), rf 492/720 (68.3%). These are in-bank
majority ceilings, not held-out classifier results. The 120 diagonal
counterfactual pairs (world/criterion marginals unchanged) differ in set
answers on 108, rf on 48 and dominance pairs on 48. Counts are not
independent replicates or claims about model generalization.
