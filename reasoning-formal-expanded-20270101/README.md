# Expanded exact specialist training bank

Stage A consumes formal records and targets. This bank uses only train sources at the pinned Lab_Train commit and retains the existing refresh evaluation files byte for byte, plus the existing independent probability-evidence held file. The train records intentionally omit prose. Each retained record keeps the original formal statement sequence and any available depth, family, pair or proof witness metadata. This bank is intended for the typed Stage A recipe.

| Source | Raw train rows | Retained formal tasks |
| --- | ---: | ---: |
| W72 refresh | 29,290 | 29,279 |
| Proof locality #425 | 6,144 | 768 |
| Direction #430 varied | 1,024 | 512 |
| Path break #366 | 2,560 | 1,848 |
| Long count #370 | 4,608 | 0; all already present in refresh |
| Evidence mix #405 | 34,172 | 14,172; its W72 base is already present |
| Background implications #418 | 3,072 | 1,536 |
| Scope #419 | 4,096 | 512 |

The canonical task preserves names and count-event order. Logic and chance clause ordering are immaterial, so their clauses are sorted for deduplication. Negative exclusion's two arguments and the conjuncts of an AND are also normalized. Gold is excluded from identity. Conflicting answers abort the build. Only one #430 export was read. #419 visual wording and #425 bilingual renderings do not multiply formal supervision. This key detects exact canonical matches within its contract; it does not try to collapse every abstract graph isomorphism.

The output has 48,627 tasks (16,477 logic, 20,852 probability, 11,298 counts). The independent Python checks use a signed Horn satisfiability test, an integer inventory ledger and exact integer Bayesian-tree marginalization. The C++23 audit separately calls the Native engine and the actual Stage A `typed_problem(..., true)` and answer-class reader on every row. Both agreed with all labels. The build checks canonical overlap against 14,206 rows in the named evaluation banks, and retained zero such overlap. #417 stayed sealed. Large-integer #427/#428 and language or causal evaluation panels are outside all source paths and are absent from the train bank.

## Next refresh experiment

The Native manifest uses `arch=typed`, `dim=576`, `steps=24`, `logic_targets=exact`, and the new bank. Keep the selected S2 architecture and optimization settings for the initial comparison, with the established two seeds and same old/new held gates. For a data-only comparison match actual sampled row dose, because an epoch now contains 48,627 tasks. Keep evaluation by family, including long count and evidence. The new A receipt must be explicitly qualified by downstream glue parent gates before a whole-system job uses it. That lineage change belongs to the input/output glue integration.

## Full context for #425 in joint Qwen

`PROOF-LENGTHS.json` uses the deployed fe000e3e tokenizer on the unchanged bilingual #425 prompts plus newline and answer. Complete row lengths peak at EN 500 and UK 684. At 512 tokens only 60/256 worlds stay intact. Inclusive length buckets at 384, 512, 576, 640 and 704 keep all 6,144 rows and all 256 worlds. The three UK buckets over 512 contain 825, 510 and 189 rows. Use a formal-bank context of at least 704 and allow explicitly for any extra packing suffix. Preserve the full source-world population and report EN/UK/world exposure. The separate ordinary text replay can retain its 512 cap. The Native length-order option requires a compatible microbatch shape, zero KL and no conflicting auxiliary parts; a one-row-per-micro fallback also preserves long rows. These are CPU/tokenizer-qualified length bounds, not accelerator fit evidence.

## Reproduction

```sh
tmp=$(mktemp -d)
python -B build.py --source /path/to/Lab_Train --out "$tmp"
diff -qr data "$tmp"
python -B verify.py | cmp - ORACLE.json
python -B proof_lengths.py /path/to/combined-proof.gz /path/to/tokenizer.json | cmp - PROOF-LENGTHS.json
```

For Native use Learning Lab source `b491b0aedde556f2aafd9f569ae9817bd6921698`. Exact header closure and engine digests are in `NATIVE-HEADERS.sha256`. Build `native.cpp` as C++23 with the pinned tree, nlohmann JSON, CPU LibTorch 2.16 and its two include roots, linking `torch`, `torch_cpu` and `c10`. Pipe `gzip -dc data/train.jsonl.gz` into the resulting executable and compare to `NATIVE.json`. No model, weight files or training are involved.
