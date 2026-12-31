# Matched ordinary implication control for #419

This train-only companion gives one ordinary condition-first rewrite for each of the 4,096 pinned #419 rows. The two arms share the same 128 worlds intentionally. Only the controlled rule text and the offsets affected by its length change. The original state convention and header, facts, background rules, names, ordered formal arguments, questions, language, final answers and row order are preserved. `source_id` joins each ordinary row to its exact #419 row. The original mixed-order and explicit-negation cells map to four distinct straightforward condition-first templates per sign. The consequent names one of the two declared states directly (for instance, “off” or “вимкнена”).

Keep the original #419 and this companion in separate qualification arms with the same W72 and #418 base, world selection and order. Each world has 32 rows, 16 distinct controlled spans across the two languages, and two occurrences of each span. Each language and sign has 256 rows per ordinary template. Train on `prompt` with the existing full B2 targets. The full prompt and byte offsets accompany every target.

## Dose verification

Each arm has 20,480 supervised statement slots (8,192 facts, 6,144 positive and 6,144 negative implications), 4,096 questions, 49,152 active named roles (40,960 statement roles and 8,192 question roles) and zero active numbers. The counts come from the pinned Native glue targets and the same active-field predicates as the B2 loss. The verification independently matches all context bytes outside the focus span and recomputes every answer with a Boolean truth table. Both arms passed the Native engine, target and tokenizer layout checks with zero skipped rows.

Exact tokenizer counts use the same tokenizer SHA-256 as the Qwen3.5-2B CPU extractor in MathRead's BOARD 12734.

| Per arm | #419 EN | Ordinary EN | #419 UK | Ordinary UK |
| --- | ---: | ---: | ---: | ---: |
| Prompt tokens | 247,296 | 249,344 | 363,008 | 363,520 |
| Tokens assigned to controlled sentence | 41,856 | 43,904 | 62,336 | 62,848 |
| Tokens assigned to question | 31,616 | 31,616 | 40,832 | 40,832 |
| Formal serialization tokens | 150,016 | 150,016 | 150,016 | 150,016 |
| Final-answer tokens | 2,048 | 2,048 | 2,048 | 2,048 |

Ordinary prompts add 2,560 tokens overall (+0.42%), all in the controlled sentence totals. The EN prompt range is 113–127 versus 114–128, and the UK range is 165–188 versus 164–188. A rewrite can shift the token positions of subsequent context, including the question. Runtime and batch padding depend on the actual grouping and were not measured. The pairing tests the combined wording treatment. It does not isolate the individual effects of clause order and surface negation.

## Reproduce

The source revision and gzip hash for #419 are in the manifest. For the independent data audit, run from this directory:

```sh
out=$(mktemp -d)
python -B build.py --out "$out"
diff -qr data "$out"
python -B verify.py | cmp - AUDIT.json
```

For the Native dose audit, use a checkout of main lab commit `52308790add255756d668a0e3ae03388f22be61c`. Set `lab` to its `tools/lab-nn` directory, `json_include` to the nlohmann JSON include directory and `tokenizer` to the pinned tokenizer directory in the Native receipt.

```sh
g++ -std=c++23 -O2 -I"$lab/include" -I"$lab/include/labnn/reasoning" -I"$json_include" \
  native_dose.cpp "$lab/src/reasoning/formal_engine.cpp" -lpcre2-8 -o /tmp/g3-ordinary-native-dose
git show 91c7ebe0344e1a126ffce2689a3406bf2c90a062:reasoning-g3-implication-scope-20261231/data/train.jsonl.gz |
  gzip -dc | /tmp/g3-ordinary-native-dose "$tokenizer" | jq -S . > /tmp/g3-scope-arm.json
gzip -dc data/train.jsonl.gz | /tmp/g3-ordinary-native-dose "$tokenizer" | jq -S . > /tmp/g3-ordinary-arm.json
jq -S '.scope' NATIVE.json | cmp - /tmp/g3-scope-arm.json
jq -S '.ordinary' NATIVE.json | cmp - /tmp/g3-ordinary-arm.json
```

CC0-1.0 synthetic material. Frozen #417 is outside the input and audit scope.
