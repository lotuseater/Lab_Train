# Matched bilingual proof edits (historical train-only candidate)

**Superseded for answer CE by #425:** actual CPU comparison found a stronger prompt-derived local incidence signature scores 384/768 (50%) across independent world folds. Preserve this immutable corpus for provenance and wording-only use; prefer the symmetric replacement in `reasoning-g3-proof-locality-20270101` after its Native token/registration check. Do not change active training or held panels.

The earlier #422's labels were valid, but its data generator let a reader answer from the queried person's shared fact and the last rule's sign without traversing the proof. Keep that bank for wording supervision only. This fresh candidate is designed to remove that exact shortcut.

256 new worlds, each with three answer labels, four matched surface forms and two languages (6,144 rows; 768 distinct formal cases, 2,048 complete rendered triples). 128 worlds redirect exactly **one interior implication's consequent** to one of three independent paths; the query, all facts, both terminal rule signs and every other statement remain unchanged. The other 128 worlds swap which subject owns a path's root; the true-to-false/unknown pairs change two facts and false-to-unknown changes three, preserving fact multiplicities. Positive, negative, and irrelevant paths coexist in each world; 5–7-step proofs, 17–21 shuffled statements. All three labels occur for the same queried person and same goal, both terminal signs are present, the queried person's shared-fact flag and all trait multiplicities remain identical, and neither terminal antecedent is an explicit fact of the queried person. Unique randomized names Mve/Jor; no sealed evaluation rows used or modified.

The independent verifier reparses every bilingual prompt, checks all byte offsets/typed fields, validates exact statement edits and identical query text in all 2,048 triples, solves all 768 distinct formal cases by exhaustive Boolean assignment bitsets, and confirms labels in all 6,144 renderings. Any deterministic answer rule using **the audited no-chain signature** (queried person/goal, shared-fact flag, two terminal rules, direct terminal premise facts, counts/depth, trait multiplicities) sees identical features for all labels in a triple: at most 2,048/6,144 correct (1/3), zero complete triples. This is a narrow shortcut audit, not a guarantee against every possible learned shortcut or an actual model score. 122,880 statements checked. Full matched three-label groups, not rows independently, are the training selection unit.

## Qualification, reproducibility

```sh
g++ -std=c++23 -O2 -Wall -Wextra -Werror generate.cpp -o generate
./generate train.jsonl
python3 verify.py . > AUDIT.regenerated.json
cmp AUDIT.regenerated.json AUDIT.json
```

Actual pinned C++23 Lab formal-engine parse/ground/solve: 6,144/6,144, source 180856b138659c1bb39a40d6adfba6d26027eda6, exact Git blobs engine 4874bd4b266ebde611eac21216d3d1e0ea9b3260, header a5bf27c49a7c302d6af93e11ab8d7da6c79ef0c2, logic_closure ccb3cbfad5e0ff45b4312b54bec5512e0eecc075. See #422's driver recipe (same verify_native.cpp) or run:

```sh
LAB=/path/to/pinned/probabilistic-learning-lab
g++ -std=c++23 -O2 -Wall -Wextra -I"$LAB/tools/lab-nn/include" verify_native.cpp "$LAB/tools/lab-nn/src/reasoning/formal_engine.cpp" -o verify_native
python3 -c 'import json; [print(r["formal"], r["answer"], r["prompt"].replace("\n"," "),sep="\t") for l in open("train.jsonl") for r in [json.loads(l)]]' | ./verify_native
```

This is a train-only candidate; actual B2/Stage C tokenization and bank registration pending. Maximum prompt 2,132 UTF-8 bytes; ensure all premises and answer fit actual 2B/9B tokenizer caps, keep complete worlds and pair exposure. Do not feed formal targets as prompt or tune on sealed #417. No model-quality claim. CC0-1.0 original synthetic data.
