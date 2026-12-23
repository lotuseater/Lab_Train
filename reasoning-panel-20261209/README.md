# reasoning-panel-20261209

The glue-net reasoning panel (seed 20261209, the PANEL_SEED of every reasoning row) as data, so that native C++ readers
and specialists use the same items without importing panel.py.

- `data/panel.jsonl.gz`: 2592 items (logic, counts, ahead; cells FS, FH, NS, NH). Each line has id, subject, cell, prompt,
  answer, and the gold problem in slot notation (`formal`, formal.serialize).
- Built by `build.py` from probabilistic-learning-lab's glue-net code at main 1822fb546 (rule-based generator, held-out wordings
  from wordings.json; no text written by a model).
- sha256 of panel.jsonl.gz: 2a8b2fd8e943e6bd1f394e222b7e83d81cf4fafccb7a245e583eda1b3ba90e23
- Check: the native engine (lab-nn formal_engine, parse_formal + solve) gives each item's answer for all 2592.
- Evaluation data only: never train on it.
