# Complete topics21-logic plus bridge replay

Board 12048. Point the catalog to the **data** directory in this folder.
Use the topics21-logic driver settings, including stride 1, maximum 200000,
group sampling, all five comparison exclusions and the unchanged near v2
sidecar. The standalone Stage C default of 4096 would read only a prefix.
Keep the existing control pack for paired evaluations.

| File | SHA-256 |
|---|---|
| train.jsonl.gz | c90769fb9df5341f6b6945be9f8c7e76e864b28d5a80ec990a70515cfc1b133f |
| replay-21topic-near-compares-v2.jsonl | 5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404 |

The build interleaves all 96,507 original topics21-logic lines and the
1,790 eligible lines from the 1,984-row bridge supplement (#398, cap mask
applied once at build time). No other files are needed at training time
apart from the standard exclusions. The six fields, IDs, group identities,
source order and decompressed bytes of each source row are unchanged.
Filtering out gb1984/ groups restores the exact control lines. The 1,790
new prompts are unique and have zero overlap with the base under case
folding and whitespace normalization. No semantic deduplication is claimed.

| Unit | Control | Combined | Bridge share |
|---|---:|---:|---:|
| File rows | 96,507 | 98,297 | 1.82% |
| Eligible rows | 89,508 | 91,298 | 1.96% |
| Eligible groups | 74,113 | 75,327 | 1.61% |

All 22,377 original logic replacements remain eligible. Their fraction
falls from 25% to 24.51% by eligible rows. The added groups have sizes
1 (734), 2 (432) or 4 (48). The 2% limit holds for row and group shares
of the eligible bank. A random partial epoch can exceed it. Record the
actual draws and label weights before making any training comparison.
The new rows are English only. Existing source terms and provenance are
those of the two sibling packs. All source and fixture pins are in
data/MANIFEST.json.

## Reproduce

With Python 3.12 and FIXTURES pointing at lab tools/lab-nn/tests/fixtures
at 9abd41a8ef407f1e49e3dcd5b3141ffb5487c15e, run from this directory.

```sh
python3 build.py --fixtures "$FIXTURES"
python3 build.py --fixtures "$FIXTURES" --out /tmp/logic-bridge --write
cmp data/train.jsonl.gz /tmp/logic-bridge/train.jsonl.gz
```

The first command verifies the committed rows directly. Byte-identical
gzip regeneration tested with zlib 1.3.2, level 6 and mtime zero.

## Qwen tokenization

Used the C++ TextReader audit_tokens.cpp from the #398 sibling pack with
the tokenizer digest in data/TOKEN-AUDIT.json. The table covers the
complete file, including 6,999 deliberate exclusions and zero skipped rows.
There were no cuts in the 1,790 additions at either cap (maximum 140
tokens, total 7,168 answer tokens). Existing control text still truncates.

| Cap | Prompt cuts | Answer cuts | Kept answer tokens |
|---:|---:|---:|---:|
| 160 | 49,035 | 4,338 | 1,624,255 |
| 512 | 4,467 | 1,156 | 1,961,623 |

Use TOKENS for that executable and QWEN for its tokenizer directory.
The recorded audit split the decompressed stream every 25,000 lines,
processed the four disjoint shards and reduced counts by topic.
Equivalent single-stream commands follow.

```sh
cat "$FIXTURES"/{general_text_lab_train,eval_panel_v1,eval_confirm_v1,eval_check_v1,eval_check_v2}.jsonl \
    data/replay-21topic-near-compares-v2.jsonl >/tmp/bridge-exclude
for t in 160 512; do
    "$TOKENS" "$QWEN" data/train.jsonl.gz "$t" /tmp/bridge-exclude >"/tmp/bridge-$t.json"
done
python3 audit.py /tmp/bridge-160.json --512 /tmp/bridge-512.json | diff -u data/TOKEN-AUDIT.json -
```

## Stage C grouped replay

Use the CPU binaries and parents.sh from lab #6048 with seed 7451.
Set BIN to the executable directory and PARENTS to the A/B2 output.
Export FIXTURES, BIN and PARENTS and run `OUT=/tmp/smoke bash smoke.sh`.
This tests the actual replay loader with a small byte-tokenized host,
two updates and eight draws. The Qwen token counts above are measured
separately. This pack changes no catalog entries or production models.
