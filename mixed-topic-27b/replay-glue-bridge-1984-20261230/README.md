# Glue-bridge supplement for topics21 (board 11986)

This is the requested **supplement**, not a replacement for general replay.
Only the 1,984 previously reviewed training rows of Lab_Train #395 are
included. No native bank, dev, challenge or #396 examples. Use the six
topics21 fields in data/train.jsonl.gz. Original IDs, prompts, responses,
languages and topics preserved. Group IDs are namespaced. Paired ledger,
comparison, carry and probability questions stay together. Language
questions sharing a sentence now share a group. 1,408 groups in all.

The v2 near file is intentionally empty. The official v2 algorithm found
zero hits against each of five fixture sets. Keep the base exclusions and
the five fixture ID lists active. This screen cannot exclude every thematic
similarity. MANIFEST.json contains source, fixture, gzip and near hashes.

## Two percent maximum

In a fixed-size eligible mix of 89,508 rows and 74,113 groups, also apply
data/cap-2pct.jsonl as a replay exclusion. It omits 194 singleton language
groups for dose only. That leaves 1,790 rows (1.9999%) in 1,214 groups
(1.6381%). Keep the base stream for the other slots. Do not simply append
all 1,984 to 89,508 if raw rows are the unit. For different denominators
regenerate the overlay using the final eligible totals and an explicit
rotation seed. A grouped sampler must cap the actual draws as well.
The overlay alone does not schedule, interleave or limit the weight of
an independently sampled stream.

## Verification

Use Python 3.12, the sibling replay-21topic-20261225/near_compares_v2.py,
PRIOR pointing to reasoning-glue-bridge-20261230 and FIXTURES pointing
to tools/lab-nn/tests/fixtures in lab 9abd41a8ef407f1e49e3dcd5b3141ffb5487c15e.

```sh
python3 -B build.py "$PRIOR" "$FIXTURES" ../replay-21topic-20261225/near_compares_v2.py data
python3 -B cap.py data 89508 74113 11986 data/cap-2pct.jsonl
python3 -B verify.py "$PRIOR" "$FIXTURES" ../replay-21topic-20261225/near_compares_v2.py
```

audit_tokens.cpp adapts the #379 TextReader audit to report every topic.
Build it as there with LABNN_VISION_TOKENIZER=1, PCRE2, C++23, LibTorch
2.16 CPU and lab-nn tests/include. Pass the tokenizer directory, gzip,
token cap and combined exclusion JSONL as four arguments. TOKEN-AUDIT.json
records the tokenizer hash and results. 160 and 384 keep every prompt and
answer (maximum 140). Limited uses 160 with the additional overlay.
A separate two-update test-host smoke on #6032 used a trained hierarchical
B2 parent and grouped epoch replay with both sidecars at 512 byte tokens.
Stage C counted 1,790 rows, 1,214 groups, zero skips, eight distinct draws.
No 2B or 27B training or catalog registration is performed here.
