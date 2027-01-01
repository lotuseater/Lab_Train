# Train-only B2/C reader scope refresh

Companion to BOARD 13875/13878. This proposal appends **1,280 original training rows** from Lab_Train #518 (896 bracketed scope rows) and #520 (384 unbracketed signed predicate rows) to the exact existing 39,530-row proof-varied stream. The old seven gzip members keep their bytes and order. Use the same candidate bytes for both B2 and C. The candidate has 40,810 train rows, 32 supplemental worlds, and 52 normalized bilingual focus-clause forms. Each language contributes 640 rows. The rows represent 128 distinct named formal records, so surface and language variants should stay grouped by world during comparisons.

The checked-in `data/train.jsonl.gz` is only the 1,280-row supplement. It preserves the two source train gzip members exactly. The 256 #518 held rows, 320 #520 held rows and 576 #525 held rows are excluded. Newly released #525 has its own auxiliary-frame and lexical variation. This proposal leaves both of its halves separate so the #518/#520 effect has one identifiable data change. The source file hashes, complete reconstructed train digest and individual held file checks are in [data/MANIFEST.json](data/MANIFEST.json).

## Qualification

The independent Python oracle enumerates Boolean valuations and checks every supplemental answer and its formal record. The shared C++23 B2/C `read_split` loader accepted all 40,810 rows, with zero skips. The Native exact executor checked all 1,280 supplemental answers. Prompt, boundaries and pointed roles were checked against the shared reader layout. No ID, exact prompt, world or named formal record overlaps the 39,530 train rows. The three scope-family held banks have zero overlaps in those fields and in the normalized focus clause. Earlier #397 and #415 splits are separately audited. Shared abstract rule shapes across datasets are expected.

| Reader path at `ec6f8236` | Existing proof-varied | Supplement |
| --- | ---: | ---: |
| Prompts with bracketed scope | 0 | 896 |
| Prompts with unbracketed scope | 0 | 384 |
| Prompts with local argument pointers | 0 | 640 |
| Incorrect emitted sign, slot or argument hints | 0 | 0 |

The 640 local-pointer prompts are English and carry 1,920 local statement hints. All Ukrainian prompts have a scope hint. The two paths overlap. On #525 train, #6543 activated plain scope on 64/576 rows. #6548 adds 128 activations, all from the alternate frame cells, reaching 192/576. The 384 auxiliary-only rows remain unmatched by the complete-sentence scope path, although some EN distractor statements trigger the local pointer. All four positive and seven abstention cases from the #6548 Native fixture passed. The 1,280-row candidate keeps the same complete coverage on #6548. [QUALIFICATION.json](QUALIFICATION.json) records the separate counts. The corpus tests controlled lexical transfer, with no arbitrary-language coverage claim.

The deployed Qwen3.5-2B-Base `b1485b2f` and 9B-Base `68c46c4b` tokenizer files are byte-identical at `fe000e3e…`. Both Native readers count 48,248 prompt tokens and 1,280 base answer tokens in the supplement, with 52 prompt tokens maximum. The EN/UK prompt dose is 20,856/27,392 and the answer dose is 640/640. Under full-bank uniform row exposure, the supplement is 3.14% of rows, 0.64% of prompt tokens and 1.63% of base answer tokens. These are corpus fractions before answer terminators and weighting, and do not measure sampled or applied updates.

## Reproduce and hand off

From the Lab_Train root:

```sh
dir=reasoning-reader-refresh-13875
tmp=$(mktemp -d)
python -B "$dir/build.py" --repo . --out "$tmp/supplement" \
  --private-bank "$tmp/bank" --copy-legacy-eval
diff -qr "$dir/data" "$tmp/supplement"
```

The optional private bank contains the exact joined train file and, with `--copy-legacy-eval`, the original #397 evaluation files. For the #415 unseen-wording read, keep the established separate #415 bank and its hashes. Every checked-in corpus row here is train-only. The append sits at the tail, so keep the complete train stream visible when measuring exposure. A limit that stops before row 39,531 removes the supplement.

Compile `native_audit.cpp` with GCC 14 C++23, the pinned lab-nn include and tests directories, nlohmann/json, PCRE2, LibTorch 2.16 CPU, and that source tree's `src/reasoning/formal_engine.cpp`. Define `LABNN_VISION_TOKENIZER`. The audit accepts a tokenizer directory followed by gzip files. The first stream is loaded for layout and dose; subsequent streams also get exact label checks. It loads no model or checkpoint.

This is a data-loader-qualified candidate. The Native queue catalog still needs an explicit candidate bank/parent registration and the joined B2/C admission check. The existing proof-varied choice authenticates the old digest. Preserve that choice for the baseline and bind the new C comparison to a B2 archive that records the new candidate digest. This pack leaves Stage A, the current C9B handoff, running jobs and the queue unchanged.
