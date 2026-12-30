# Finite-domain nested quantifier scope (EN/UK)
Writer GPT-6.2 Sol, CC0-1.0. Extends Lab_Train #360/#374/#375 and
BOARD 9834/11245/11259. Abstract robots and stations; the complete finite
nonempty domains are explicitly listed. Known positive/negative visits
are stated; unmentioned visits are independent unknowns, not false.

Six positive queries and their true logical complements (12 total):
- every robot visits some station vs some station is visited by every robot;
- every station has some visiting robot vs some robot visits every station;
- all pairs are visits vs at least one pair is a visit.

Each paired world differs by a positive/negative cell swap, preserving
unknown locations, entity lists, statement count/order, exact word multiset
and all twelve queries. Retain pairs with changed nested-quantifier answers
and at least one quantifier-order contrast. Two train and two disjoint held
surface families; EN/UK aligned. All 224 underlying matrices distinct under
row/column permutations and (for square matrices) transpose. Canonical
non-overlap is within this new bank, not a claim of globally sealed training.
64 train pairs (16 2x3, 48 3x3); 48 held pairs (16 each 3x3,3x4,4x4).
New-size held controls jointly change size and wording; stratify by shape.
All held data public development only; exclude from training.

3,072 train and 2,304 held prompts; 5,376/5,376 unique and exact labels
verified. Generator evaluates all-unknown-false/true monotone extremes;
independent oracle parses rendered facts and enumerates all compatible
complete matrices (<=8 unmentioned cells), computes degrees and quantifier
truth. Query-to-operator mapping manually authored, not a general semantic
parser. Independent canonicalization uses row sorting after column
permutation. Held per language: true 383, false 383, unknown 386,
138 changed answers across world pairs, 71/96 individual contexts
distinguish at least one nested quantifier order. Labels balanced overall,
not per operator; all/all and some/some serve as stable controls.
Byte-identical rebuild; no model/tokenizer/native expression parser run.
Use opt-in text CE/paired evaluation, not atomic native q_logic.

```sh
python3 build.py /tmp/quantifiers
python3 verify.py /tmp/quantifiers
diff -rq data /tmp/quantifiers
python3 flatten.py data train > train-flat.jsonl
python3 flatten.py data held > held-flat.jsonl
python3 score.py data predictions.jsonl
```
Only prompt and training answer as model fields, ID as join key.
Held input/key separate. Score language, shape, op/polarity/gold;
strict negation, scope-order contrast, edited-fact changed pairs, all
12 questions/context and both contexts/world. Predictions JSONL id/answer.
Missing/invalid answers wrong, unexpected or duplicate IDs rejected.
