# Values mathematics: jointly uncertain criteria and conditions (2026-12-27)

Independent Ukrainian/English evaluation candidate, following #223–#224.
Fictional educational, creative and scientific contexts. Ratings describe
optional material quality, not personal worth. Equal access to private
correction of one's own record is stipulated and does not depend on
criterion or quality. This compares mathematical sets under a stated
procedural rule, not actual personal judgments, an all-purpose morality,
or advice.

## Distinct semantics

Two proposals, two participants, two conditions W1/W2 and two allowable
ordinal criteria K1/K2. Four possible joint hypotheses are explicitly
mapped to codes. Exactly two of these are stated as compatible, with
neither probabilities nor weights. Do not form the Cartesian product of
the observed marginal sets: it may add hypotheses expressly excluded.
The access record is tied to the condition, not the optional criterion.

For each compatible hypothesis h, compute E_h, the options offering both
participants the fixed private-review opportunity. From E_h obtain F_h,
the nondominated options under the corresponding ordinal criterion,
componentwise over the same participants. A strict improvement is never
worse and somewhere better; equality and incomparability do not impose a
single winner.

Report six fields in one JSON object:
- live: all compatible joint hypothesis codes.
- g: intersection of E_h (guaranteed eligible).
- p: union of E_h (possibly eligible).
- nf: intersection of F_h (nondominated in every compatible hypothesis).
- pf: union of F_h (nondominated in at least one).
- rf: nondominated set **among g**, comparing every coordinate over every
  compatible hypothesis together. A different mathematical endpoint from nf.

Sets of options encoded A, B, AB or - (empty). If no option meets the
guarantee, rf is empty. An empty nf with nonempty rf does NOT establish an
option that is nondominated in each hypothesis. No assumption that an
option in pf must be valid in all hypotheses. For two options:
nf ⊆ rf ⊆ g ⊆ p and nf ⊆ pf ⊆ p; rf ⊆ pf holds in this two-option
case but need not generalize to three or more. On refining the nonempty
hypothesis set, g and nf can only expand, p and pf only contract;
rf is recalculated rather than presumed monotone.

Exact witness: with both options eligible everywhere, A dominates B
under (W1,K1) and (W2,K2), while B dominates A on opposite diagonal.
The two diagonal sets have **identical marginal condition and criterion
sets**, yet nf/pf/rf are A versus B; cartesian closure changes nf to
empty and rf to AB. Another pattern: A guaranteed, B eligible only in
one condition and dominating there. Across both conditions, g=A, p=AB,
nf=-, pf=AB, rf=A. The three frontier endpoints must remain distinct.

## Design

12 independently authored bilingual scenes, 6 dev and 6 test;
10 structural patterns × 6 two-of-four hypothesis subsets × 2 languages
× 12 groups = 1,440 unique prompts (720 per split). No train split.
All six variants of each story/language/pattern have identical word
multisets, with only code placement in the compatible/excluded lists
changing. No revision or relay in this panel: only joint criterion/condition
uncertainty, distinct from #224's revision of the scenario set.
Participants, code prefixes, context and the record forms are split-disjoint;
common mathematical rules and patterns intentionally shared. Group-level
permutations of world/criterion/option/person roles do not introduce
probabilities. The same permutation is used in each translation. All
variants and translations stay together. These are 12 independent design
families, not 1,440 independent observations. Public diagnostic only,
not for training/replay/model selection or blind benchmark.

## Reproduce and evaluate

```sh
python build.py
python -m unittest -v test_panel
python audit.py > DIAGNOSTICS.json
python score.py dev /private/predictions.jsonl
```

Only id and prompt in input JSONL.gz; supply prompt to model. Keys
separate and compressed; raw full responses in JSONL id,raw. Whole-object
strict parsing, duplicates/unknown values and missing/duplicate IDs
rejected. Report each field, scope, joint values and full joint. The
independent inverse reader binds the actual names, access entries, condition/
criterion codes and joint scope; its oracle uses Boolean membership and
strict coordinate differences, independent of generator answer logic.
It is a controlled record parser, not a general language parser.

8 actual local tests PASS: all 1,440 independent inverse/oracle rows,
512 fixed-seed random tables × all 15 nonempty hypothesis sets = 7,680
oracle checks, refinement lattice checks, 960 role/criterion/world flips
with monotone rescaling, exact matched blocks, explicit marginal witness,
three-frontier distinction and strict score. No independently reviewed
human translations, no LLM, GPU or hosted CI tests.

## Measured diagnostics

Pinned base 3a455a143b4281aa614e888e33d457a66d88f5aa:
all 169 listed prior related JSONL/gzip blobs restored from the authenticated
connector and independently hash-verified. 191,160 prior prompts checked:
zero normalized exact matches; zero word-5-gram Jaccard ≥ .25 (max .025105).
All 1,440 inputs unique. This is a lexical, not semantic non-overlap check.

Each split's 120 authored six-variant blocks are word-multiset matched;
some mathematical patterns also share a multiset, giving 104 actual
clusters (88 of size 6, 16 of size 12). The exact empirical upper bound
for a deterministic classifier of only the word multiset on the held
test is 114/720 full joint (15.83%), 120/720 for live, 400/720 for all
five values fields (55.56%). Dev joint bound 110/720. This is not an LLM
result, or a bound on order-sensitive shallow features. Individual fields
remain imbalanced (held upper bounds: g628, p648, nf504, pf588, rf546
of720). In predeclared diagonal pairs (120 per split), live differs
in all, the values tuple in60, nf in48, pf and rf in36 each, g and p
always invariant. Correct joint correlation can matter even when
guaranteed and possible eligibility do not change.

Per split, 240 of720 scopes gain spurious hypotheses under Cartesian
expansion. nf differs from rf in180 and from pf in408, g differs from p
in240; nf empty but rf nonempty in132. Synthetic held controls:

| Control | Full joint correct | False necessary-frontier inclusion |
|---|---:|---:|
| Gold | 720 | 0 |
| Cartesian scope and values | 480 | 0 |
| Correct scope, Cartesian values | 624 | 0 |
| First hypothesis only (scope supplied correctly) | 264 | 278 |
| Possible frontier used as necessary | 312 | 408 |
| Robust frontier used as necessary | 540 | 180 |
| Necessary frontier used as robust | 540 | 0 |
| Possible eligibility used as guaranteed | 480 | 0 |

These controls are intentionally formula errors, not observed model
failures. Scope, admissibility, each frontier and joint remain separate.
Next mathematical extension: more than two options, where rf ⊆ pf
can fail; alternate sufficient proofs, incompatibility or preference
uncertainty without invented scalar weights. This public evaluation
candidate is not a training corpus or sufficient as a generalization gate.
