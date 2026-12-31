# Bilingual compositional logic training candidate

**Post-merge scope correction.** This corpus is suitable for bilingual wording/record-supervision experiments, not compositional answer CE: the queried person's explicit trait sharing alone distinguishes every unknown, and one terminal rule's sign distinguishes every remaining true/false. A no-chain classifier on those features gets 6,144/6,144. Use the separate [matched-proof candidate](../reasoning-g3-matched-proof-20261231/README.md) for chain-sensitive answer experiments; qualify its tokenizer/Native bank first. The original labels and artifacts are preserved.

BOARD 12914: the scope B2 7,468-update run nearly memorized its existing training bank but lost English and Ukrainian held statement/implication accuracy. A further identical frozen-reader run is not the proposed remedy. This train-only candidate adds controlled compositional language and longer paths for the existing typed formal engine and later joint language tasks. It is not a claim of model improvement.

256 independently generated named worlds, 768 distinct formal query cases and 6,144 question renderings (1,024 of each answer per language); 15–19 statements per row, 3–7-step decided proofs, 3 persons with independent facts, alternative person for unknown, sign-changing final implication, irrelevant branches, an exclusion distractor, shuffled premises. Each semantic case has four surface variants in both EN and UK. Within each world, every statement is independently assigned a base style and then rotated, so facts and rules use mixed wording frames and both authored argument orders. Do not count the eight renderings as independent worlds. No eval-row text or names were used to build this corpus; namespace Nym/Zyq is new relative to #419's Qov and #420 variants. No held corpus is supplied or modified, and #417 remains sealed. The structural families are intentionally similar to real logic training, not evidence of disjoint semantic structures from all historic banks.

Train with the complete 24-row group as the grouping unit; feed the natural prompt only, preserve typed targets and UTF-8 byte offsets. For plain language CE, preserve balanced answer tokens and use the answer without exposing the formal record. Native bank registration, actual tokenizer coverage/truncation and real training qualification are pending. The longest prompt is 1,929 UTF-8 bytes; do not assume it fits any fixed 512-token budget. Avoid mixing exact held or development text into CE. The 3,734-step scope remains current 2B joint parent.

## Reproducibility and qualified evidence

```sh
g++ -std=c++23 -O2 -Wall -Wextra -Werror generate.cpp -o generate
./generate train.jsonl
python3 verify.py . > AUDIT.regenerated.json
cmp AUDIT.regenerated.json AUDIT.json
```

Independent Python verifier decodes the 24 fact/rule templates and eight question templates, checks all byte offsets, canonical formal records, unique names between worlds, exact bilingual semantics, balanced strata, proof distances, and solves all 768 distinct formal cases by exhaustive Boolean truth assignments represented as bitsets. 6,144/6,144 row labels and 104,400 clauses verified, deterministic bytes. No model results.

The exact real C++23 Lab formal engine (source revision 180856b138659c1bb39a40d6adfba6d26027eda6, blobs engine 4874bd4b266ebde611eac21216d3d1e0ea9b3260, header a5bf27c49a7c302d6af93e11ab8d7da6c79ef0c2, logic_closure ccb3cbfad5e0ff45b4312b54bec5512e0eecc075) was fetched, locally checked by git hash-object and compiled using GCC14.2 C++23. Run from the generator folder with an exact checked-out lab source path:

```sh
LAB=/path/to/pinned/probabilistic-learning-lab
g++ -std=c++23 -O2 -Wall -Wextra -I"$LAB/tools/lab-nn/include" verify_native.cpp "$LAB/tools/lab-nn/src/reasoning/formal_engine.cpp" -o verify_native
python3 -c 'import json; [print(r["formal"], r["answer"], r["prompt"].replace("\n"," "),sep="\t") for l in open("train.jsonl") for r in [json.loads(l)]]' | ./verify_native
```

The exact pinned engine passed all 6,144 parse, ground, and solve checks. This is native formal-engine logic qualification, not B2/Stage C loader/tokenizer qualification or model training. Original CC0-1.0 synthetic material.
