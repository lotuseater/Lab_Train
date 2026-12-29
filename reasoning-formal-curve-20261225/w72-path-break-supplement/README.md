# Broken implication paths: independent training supplement

Requested in Learning Lab BOARD 10899 and 11013, after the conjunction
supplement (#365) repaired missing-conjunct reasoning but reduced accuracy
on the 97 original held path-break controls. This opt-in bank teaches
the specific connectivity error without touching those held controls.

* Train: 2,560 rows in 320 new worlds; dev: 640 rows in 80 other worlds.
* 1–5 required positive implication rules, 64/16 worlds per depth,
  three phrasing styles, randomly ordered records and ordinary names.
* Two quartets per world. For the denial quartet: intact proof implies
  false, swapping one required rule consequent with a distractor implies
  unknown, swapping two irrelevant consequents still implies false,
  and affirmation of the far consequent implies unknown.
* The forward quartet has matching true/unknown path and irrelevant
  controls, plus a supporting fact assigned to the other person.
* Consequent swaps retain both rule antecedents, exact question, sign
  of the added fact, number of records, word and punctuation multiset.
  The relevant swap touches exactly one witness rule; the irrelevant
  swap touches none. Word-order changes test actual connectivity.
* Independent train/dev worlds, name and trait vocabularies. Exact
  normalized prompt overlap with all 97 original held path controls is
  zero at the pinned source recorded in QUALIFICATION.json.

This is the same formal record wire as #365. Keep dev out of training.
Preserve original held_tollens_path as a separate retention gate; for a
model trained on this bank it is now a novel-world, not novel-kind test.
Compare tollens + conjunction supplement + fact cuts with and without
this supplement at matched update and compute budgets, score original
held_tollens, held_tollens_path, crossed held, and ordinary dev separately.
Do not interpret data QA as model improvement. Native catalog wiring,
actual tokenizer lengths, and model training still need qualification.

Reproduce:
```sh
python build.py /tmp/path-bank
python verify.py /tmp/path-bank
```
The builder uses CNF DPLL; the independent checker parses every prompt,
uses Horn fixed-point feasibility for both polarities, checks all witness
rules, verifies matched variants and no split overlap. The complete
build was byte-identical on repetition. No GPU.
