# Dated-memory capacity replay, train only

BOARD 13718. A separate Stage C dated-replay.v1 bank for use after a compatible fresh C parent. Existing #471 train reaches only 3–6 simultaneously visible dated nodes. This bank supplies 96 rows at each of 8, 16, 32, 48 and 64 nodes.

The corpus contains 240 new histories in 120 prompt-matched pairs, each rendered in English and Ukrainian. Each pair has identical prompt bytes in each language, identical query, cutoffs and visible capacity, and different correct answers. There are 48 worlds per width with target slots at the beginning, middle or end of Native's support-key order. Missing-target variants keep the same width by occupying the intended slot with an unrelated record. The independent checker parses the actual bilingual questions and validates both required operands when a question calls for arithmetic.

| Query family | Paired histories |
| --- | --- |
| Gallery chart difference | Known revised quantity, or withdrawn quantity |
| Greenhouse seedling sum | Earlier observed quantity despite a later backdated edit, or a quantity not yet observed |
| Studio captioned-clip retrieval | Valid on the effective boundary, or expired exactly at that boundary |
| Library headset retrieval | Dated revision superseding an undated record, or an ordinary undated value |

Two wording styles per family preserve the same answers and keep the eight temporal scopes evenly represented. There are 240 numeric, 180 UNKNOWN and 60 UNDATED-with-quantity rows. The data use a new seed, entity codes, fields, context wording and question forms. The verifier checks the baseline and held inputs for row/group ID, exact/number-and-ID-masked prompt, full history and visible snapshot collisions. It does not open old held gold keys. See ORACLE.json for all 21 pinned input blobs checked. The 65-node rejection fixture stays with #486 and never enters training.

## Native handoff and dosing

Use `data/train.jsonl.gz` with the exact manifest SHA and the existing strict dated replay reader (stride 1, row cap 480, token cap 512, 64 nodes). `data/index.jsonl.gz` is audit-only and identifies the paired worlds, requested slot, scope, language and exact visible width. Keep it out of writer and host inputs. Use the same file and draw order for a history ON/OFF comparison. Compare an expanded-capacity replay mix to #471 only in a separate matched data experiment. Match supervised answer tokens and log actual draws by width, language and scope.

The token receipt measures the complete Native supervised answer span with the deployed Qwen 2B/9B tokenizer `fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927`. Those counts are for one complete pass over the file. Repeated draws and sampling weights determine the actual training exposure. The exact #471 baseline, #486 held panel and live jobs are untouched. No model weights were loaded.

Reproduce from a checkout containing the pinned overlap sources:

```sh
dir=reasoning-dated-capacity-train-20270101
tmp=$(mktemp -d)
python -B "$dir/build.py" --out "$tmp/data"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/verify.py" --repo . --data "$tmp/data" | cmp - "$dir/ORACLE.json"
```

Build the Native verifier with compile-native.sh from this directory using Learning Lab source `1961934d702ccff9de7299a6842725b69dc51ad7`, CPU LibTorch 2.16, and the nlohmann include directory. Invoke `./native TOKENIZER_DIR data` and compare with `gzip -dc NATIVE.json.gz`.

### Observed one-pass supervision

| Visible nodes | EN answer tokens | UK answer tokens | Total |
| ---: | ---: | ---: | ---: |
| 8 | 179 | 179 | 358 |
| 16 | 180 | 180 | 360 |
| 32 | 177 | 177 | 354 |
| 48 | 178 | 178 | 356 |
| 64 | 176 | 176 | 352 |
| All | 890 | 890 | 1,780 |

Native accepted all 480 complete rows. The actual maximum prompt plus answer length is 93 tokens in English and 143 in Ukrainian. Supervision is 2–7 tokens per row, including the Native response boundary. The history bank enters a separate path. Its largest visible memory item is 24 tokens, and the largest aggregate across the 64 nodes is 1,530 tokens. The 512 replay cap covers the prompt and supervised answer sequence. #471 has 628,398 answer tokens in a complete pass, so using each bank once would give very different supervision. A first matched trial must choose a shared token budget at admission, without pretending that row counts or full passes measure the same dose.
