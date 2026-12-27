# Values: revision of the possible-world set and procedural guarantees (2026-12-27)

A new independent Ukrainian/English diagnostic following #223. Uses
fictional educational, creative and scientific club records; no actual
personal eligibility, value-of-person scores or advice. Model is a
stipulated abstract procedural principle and ordinal resource comparison,
not a universal moral theory.

## Distinct mathematical task

Two designs and four named hypothetical conditions; each design/condition
provides (1) whether each of two individuals has a private means to request
correction of their own record, and (2) a 1–4 ordinal material-usability
rating for that individual. The conditions are shared by the designs,
not separately drawn. The latest signed announcement by one fictional
register determines which conditions are possible. An old statement and
an unsigned copy cannot replace the current one.

Two current announcement types:
- declaration: exactly two named conditions possible, the other two excluded;
- withdrawal of the restriction without replacement: all four remain
  possible, not zero possible conditions and not proof that all occur.

Let W be this nonempty possibility set. A design is G if both individuals
have access in every condition in W; M if that holds in some but not all;
N if it holds in none. These labels express the stipulated model, not
knowledge of the actual future. Compare only G designs: coordinatewise
ordinal Pareto order over the same individual and same condition in W.
A/B dominates if never worse and sometimes better; E equal; I incomparable;
X inapplicable. Frontier is all nondominated G designs, or empty. No sums,
personal worth attribution, probabilities or factual action recommendations.

The separate output fields are `live` (all current scenario codes),
`a,b` (G/M/N), `r` (A/B/E/I/X) and `frontier` (A/B/AB/-).
Score exact full continuation, exact current scope, separate values
fields and joint scope+values. The correct mathematical final field
is not evidence of correctly extracting the live set. Unknown, impossible,
retracted and disallowed remain distinct. No claim of actual LLM behavior.

## Strict lexical matching

12 independent original bilingual scenes; 6 dev and 6 test. Six structural
patterns per scene; same table over a given group, language and pattern.
All six distinct two-of-four declarations, crossed with which announcement
(declaration or withdrawal) has the later timestamp. The earlier archive
and relay are unchanged. Each 12-row block has **identical word multiset**
(not identical token sequence); a relay does not create an additional
announcement. All codes appear once in every declaration regardless of
selection. Mixed-chronology test prose contrasts with chronological dev;
people, scenario-code prefixes, sources, contexts and forms are disjoint
across splits. The fixed rule and mathematical patterns intentionally shared.
Groups of variants and translations remain together.

12 groups × 6 patterns × 12 settings × 2 languages = 1,728 distinct
prompts (864 dev, 864 test). No train split; no automatic training/replay
use and no claim of blind generalization. This is a fresh diagnostic,
not another rendering of #223's data. No independent bilingual human review.

## Exact independent verification

```sh
python build.py
python -m unittest -v test_panel
OPENBLAS_NUM_THREADS=1 python audit.py > DIAGNOSTICS.json
python score.py dev /private/predictions.jsonl
```

Python 3 stdlib. Inputs `*.jsonl.gz`: send only prompt to model; IDs for
joining. Keys compressed separately; predictions JSONL `id,raw`. Malformed,
repeated or missing fields/IDs are invalid. The inverse reader independently
checks the literal log and table, timestamps, source, correct relay,
condition-code coverage, and all labels via maximal-set enumeration.
It is a fixed-format parser, not a general natural-language reader.

8 local tests passed: 1,728 exact inverse/oracle rows, all 3,840
single-design access-mask/possible-set cases with refinement controls,
4,032 role/option/condition permutations with monotone ordinal rescaling,
2,048 random independent paired designs, complete 12-row factorial blocks,
strict score and rejection of altered revision/source. The 3,840 mask
test repeats one design in both options, not all pairs of access masks.
Finite outcomes use 12 authored groups rather than IID rows.

## Actual local diagnostics

Pinned Lab_Train main 57c3f74186ec7015a1534dd8963d39e23ba6d1bd:
167 prior related JSONL/gzip candidate files, 189,432 prompts, all exact
blob SHA checked. 1,728 unique normalized prompts: zero normalized exact
matches and zero 5-word Jaccard >= .25 (maximum .019277). This is lexical,
not a guarantee against semantic duplication.

Within each split all 72 blocks of 12 are exact word-multiset matched.
For a deterministic classifier seeing only that multiset (even allowed
the best label per multiset), the exact empirical maximum is:
- full joint / exact live scope: 432/864 (50%);
- declaration-only full joint / scope: 72/432 (16.7%);
- values fields jointly without scope: 648/864 (75%); frontier 684/864
  (79.2%); relation 780/864 (90.3%).
Thus lexical matching addresses the joint shortcut but **does not** make
every field equally difficult. The last two fields remain dominated by
an imbalanced distribution (per split a/b G252 M576 N36; r A24 B24 E24
I132 X660; frontier A72 B72 AB156 -564). Do not use as a standalone
generalization gate or mistake a word-multiset bound for measured model
accuracy or a bound on all shallow sequential features.

Each split contains 432 paired declaration-vs-withdrawal cases; live and
joint change on all 432, the values tuple changes on 216, frontier on
180. Retain both invariants and changing endpoints. The pair is not
independent from the other pair variants in its scene.

Artificial controls, 864 held unique inputs:

| Control | Exact live | Values tuple | Full joint |
|---|---:|---:|---:|
| Exact reference | 864 | 864 | 864 |
| Superseded archive | 72 | 378 | 72 |
| Previous signed update | 0 | 432 | 0 |
| Always all four possible | 432 | 648 | 432 |
| Always declared pair, even if withdrawn | 432 | 648 | 432 |
| Correct live, compare all four | 864 | 648 | 648 |
| Correct values, stale scope | 72 | 864 | 72 |

The archive shortcut's exact values count differs between splits because
the archive pair is group-specific (dev 412/864); the complete joint
counts above apply to held test. All results are local deterministic
controls, no LLM/CI or GPU evidence and no training admission. Future work:
fresh families with better balance over the values fields, including an
explicitly declared uncertainty set for the criterion rather than only
scenario scope; independent human review before benchmark release.
