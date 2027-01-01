# Expanded dated-memory replay from #330

A train-only dated-replay.v1 bank for BOARD 13534. It converts the original #330 training rows using the same prompt-only notice projection and response join as the [#340 smoke bank](../stage-c-replay-smoke-v1/README.md). Proposed Native ID: `dated-expanded-v1`. #340 remains the frozen 96-row smoke. The #330 held and #346 restoration panels stay separate.

All 11,520 original rows fit the tested context. Screening removed 12 complete training worlds, or 288 rows. Before filtering, 40 rows had complete projected histories matching a held history. A total of 100 rows, including those 40, matched a held visible memory payload even though the prompts and world IDs differed. Dropping whole training groups preserves all language, cutoff and counterfactual pairings and prevents those payloads from reaching the dated reader. The released 11,232 rows have zero checked overlap with #330/#346 in IDs, world IDs, normalized memory-only prompts, full history fingerprints, visible memory payloads or their joined effective instances. No held gold key was needed for this audit.

| Measure | EN | UK |
|---|---:|---:|
| Released train rows | 5,616 | 5,616 |
| Complete prompt tokens, totals | 1,291,920 | 2,143,572 |
| Supervised answer tokens, totals | 300,159 | 328,239 |
| Maximum prompt tokens | 237 | 391 |
| Maximum answer tokens | 74 | 79 |
| Maximum prompt plus answer tokens on any row | 311 | 470 |

There are 468 worlds with 24 rows each. The sidecar `groups.jsonl` pins the eight language/observation/effective cells per world and each base/current/stale triplet. All 3,744 current/stale pairs change both the visible memory state and the numeric answer. The corpus has 120 distinct prompt texts and 7,478 distinct prompt-plus-visible-memory inputs. Grouped variants deliberately reuse some visible inputs. Do not treat all rows as independent worlds. Materialized after-cutoff events occur in 2,580 rows. The projector checks their visible events against physically pruned inputs at the same cutoff.

The packet has exactly seven fields. The exporter passes only the journal and cutoffs through the history projector, then joins the unchanged #330 training response. The arithmetic, evidence IDs and equation sequence independently agree with the projected visible records for all retained rows. Numeric facts in event descriptions come from the original journal. Labels, provenance digest and trial grouping stay outside writer inputs. Stage C's dated reader removes `history` before tokenizing the prompt and response and applies its causal cutoff before encoding visible records. Its canonical source-fact representation is shared across the two languages. The group sidecar and exclusion log contain train identities and serve only the data audit.

## Native use and verification

Read the complete immutable file with stride 1, row cap 11,232 and the separately registered exact SHA. Use the same file and draw order for ON/OFF. Recommended replay token cap is 512, leaving room above the 470-token minimum of this reader serialization. At 470, actual Native C++23 accepted every row using the deployed 2B/9B tokenizer. At 469 it rejected an incomplete row. Verified node capacity is 64, with up to six visible history versions and 16 prompt layout statements. No model was loaded. Any mixed general text/math replay or gradient comparison remains a separately matched deployment decision.

Rebuild with Python 3.12 and the upstream projector from Learning Lab commit `5cee46a14ee22ad62c3823d47319d223be433f08`. Compile its [dated notice audit](https://github.com/lotuseater/probabilistic-learning-lab/tree/5cee46a14ee22ad62c3823d47319d223be433f08/results/dated-notice-projection-1229) as documented there. In the commands below, `UPSTREAM` is that source directory, `BANK` is the parent #330 root and `RESTORE` is the immutable #346 sidecar directory.

```sh
python -B UPSTREAM/replay_pack.py BANK PROJECTOR projected --groups 480
python -B verify.py UPSTREAM PROJECTOR projected/full.jsonl.gz \
    BANK/data/train.jsonl.gz BANK/data/held-input.jsonl.gz \
    RESTORE/prompts.jsonl.gz RESTORE/history.jsonl.gz \
    rebuilt-groups.jsonl held-ids.txt exclusions.json --screened rebuilt-train.jsonl.gz
cmp rebuilt-train.jsonl.gz data/train.jsonl.gz
cmp rebuilt-groups.jsonl data/groups.jsonl
cmp exclusions.json data/EXCLUSIONS.json
bash compile-native.sh LAB_NN LIBTORCH NLOHMANN_INCLUDE
./native TOKENIZER_DIR data/train.jsonl.gz PACK_SHA256 held-ids.txt 470 11232
```

`data/MANIFEST.json` pins both source commits, input hashes and released data. The numbered #346 held answer or history packs remain in their original locations. The original #330 materials and their reuse terms apply.
