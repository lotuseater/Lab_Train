# G3 proof locality — replacement for #423
Train-only corpus; 6,144 bilingual renderings in 256 fresh matched three-label worlds. The previous #423 remained vulnerable to a local incidence shortcut: a rule target was also a third party's explicit fact in two of three interior-edge cases. Here all three people have symmetric prefixes; the controlled outgoing edges are permuted rather than one edge redirected. Both terminal signs and irrelevant paths remain. Query, statement order, sentence lengths and named signed/directed vertex degrees are equal across the three variants; positive, negative, unknown require reasoning over the intended 5–7 implication steps.

## Actual CPU qualification
| Check | #423 | This corpus |
|---|---:|---:|
| Local incidence signature, held-out 5-fold by world (semantic cases) | 384/768 (50%) | 256/768 (33.33%) |
| Signature identical across rendered triples | 1,024/2,048 | 2,048/2,048 |
| Named signed/directed degree equality (worlds) | 128/256 | 256/256 |
| First joint signed 1-WL distinction by world | 128 at radius 1, 128 at 3 | 160 at radius 3, 96 at 4 |
| Native C++ parse/ground/solve of new UTF-8 prompts | — | 6,144/6,144 |

Actual old gz SHA256 d4f224d4b4c0308a4a046572215eda2e6a098f288259b0e7d878423b49b3658c was verified. Compare uses only prompt-derived facts, rules and query, not formal answer strings, IDs or contrast metadata as predictor features. 5-fold groups are independent worlds; both raw prompt sets and entity names are disjoint. The stronger signature is a narrow shortcut test, not a universal lower bound or evidence of improved trained Qwen. The 1-WL test jointly canonicalizes the signed directed neighborhoods and identifies when full graph histograms differ, not a claim of minimal algorithmic complexity. Independent bilingual reparse checked all offsets, labels, 768 distinct semantic cases for satisfiability and consistency, and 138,240 new statements. `verify_locality.py` separately confirms shortest proof lengths and all rendered triples. Generator C++23 optimized and UBSan byte-identical.

## Reproduce
```sh
g++ -std=c++23 -O2 -Wall -Wextra -Werror generate.cpp -o generate
./generate new.jsonl
python3 verify_locality.py new.jsonl
# old.jsonl = decompressed exact #423 data/train.jsonl.gz (not a held set)
python3 verify_full.py old.jsonl new.jsonl > AUDIT.regenerated.json
cmp AUDIT.json AUDIT.regenerated.json
python3 pack.py new.jsonl data
```
Native C++23 engine source 180856b138659c1bb39a40d6adfba6d26027eda6, exact blobs engine 4874bd4b266ebde611eac21216d3d1e0ea9b3260, header a5bf27c49a7c302d6af93e11ab8d7da6c79ef0c2, logic_closure ccb3cbfad5e0ff45b4312b54bec5512e0eecc075. See NATIVE.txt and verify_native.cpp; convert raw lines to tab-separated formal/answer/prompt with newlines replaced by spaces.

## Adoption
Prefer this corpus over #423 for **future answer-CE training**, after real Native tokenizer and complete-world registration. Old #423 may remain wording-only; neither old nor new may change independent sealed #415–417 or active/pinned training. Four immutable complete-world shards under data/, concatenate decompressed files in manifest order (raw SHA256 ad5e281cc3cee5adb97ebb51ce2c4aef329249a88d4eec3b957d3586d00690e1). New 21/24/27 statements, max UTF-8 prompt 2,701 bytes; actual 2B/9B token lengths and full labels need checking. If cap fails shorten or increase qualified context, never truncate premises or select individual labels. Only after Native preflight use as default replacement for #423 in upcoming candidate bank; no automatic model change or claimed Qwen gain. CC0-1.0.
