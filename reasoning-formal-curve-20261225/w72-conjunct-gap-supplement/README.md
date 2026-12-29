# Conjunction missing-fact training supplement
BOARD 10973: small specialists mastered exclusions and rule cuts but still
missed a fact needed by a conjunction. Add explicit supervision, not a copy
of the old held rows. This is a new English formal-wire bank for Stage A
and possible later B2 qualification.

* train: 2,304 rows, 288 independent synthetic worlds.
* dev: 576 rows, 72 other worlds, disjoint names and predicates.
* 144/36 worlds of each family (pure r_and and r_and followed by r_ifnot).
* Six chain depths (1–6), both orders of the conjuncts, three wordings.
* Each world has two four-member groups: denial (false/unknown) and forward
  proof (true/unknown). Within a group the question, all other records and
  wording positions stay fixed. The missing-fact twin changes only its owner;
  the unrelated-fact control also changes only an owner but leaves the
  answer settled. A path-break twin swaps two rule consequents with an
  irrelevant branch, leaving their word multiset identical. Both pivots
  must be learned; unknown is not false.
* All settled rows require r_and, and witness_rules names each individually
  necessary rule. Unknown rows have no witness.
* People selected randomly from ordinary names with no role or split prefix.
  No predicate overlaps either of the old #361 physical-property vocabularies.
  The dev split uses entirely different names/predicates.

The original #361/#362 held stays byte-for-byte unmodified, but for a model
trained on this supplement its missing-conjunct cells are no longer a novel
kind; they remain unseen worlds and wordings. Keep prior held_tollens_path
as a separate retention gate, since previous training hurt it. Compare
equal updates/compute, the original training plus this supplement vs the
original without; optionally sample the same number of additional controls.

Run:
```sh
python build.py /tmp/conjunct
python verify.py /tmp/conjunct
```
The generator uses CNF DPLL; independently the verifier parses every prompt
and uses Horn fixed-point feasibility under both query polarities, checks all
necessary rule witnesses, matched changes, exact labels, all 2,880 unique
prompts and no train/dev world/name/trait overlap. A repeat build was
byte-identical. Native C++ bank/catalog/tokenizer and actual model training
remain unqualified; never include the dev split in training.
