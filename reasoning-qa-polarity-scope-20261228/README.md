# Question polarity in registry dialogues

This English–Ukrainian diagnostic follows BOARD 7871 and 7877. A registry record
can say “Yes” to “Does its label have the setting excluded?” or “No” to the
same question with “included”. Both records exclude the label. The request
asks whether a separate signed statement follows from the complete record.

- **Train** contains 576 labeled rows across 24 worlds with decisive proof depths 1–3.
- **Held** contains 288 prompt rows across 12 worlds with matched depths 2–4.
  Each language has 48 true, 48 false and 48 unknown rows. Feed
  `data/held-input.jsonl.gz` to the evaluator and keep the public key out of prompts
  and training. Worlds, identifiers, source wording and grammar differ by split.
- Each world renders both assignments of opposite signed terminal rules, three
  query targets and two reply encodings in both languages. Flipping the wording
  and reply together preserves the truth of every recorded status. Swapping the
  terminal conclusions flips the two supported queries. The third query
  remains unknown because both completions are consistent with the record.
- Labels and decisive depth come from forward derivation. An independent
  CNF satisfiability oracle checks the result after parsing the rendered
  documents in both languages. The manifest records the generator seed, CC0
  provenance, file counts and hashes.

## Static results

The shortcut that reads “yes” as positive and “no” as negative on every
registry line gets **108/288** held rows and **0/12** complete worlds.
It gets **6/96** true, **6/96** false and **96/96** unknown rows.
It gets both members correct in **48/144** equivalent reply pairs and
**6/96** decisive rule-swap pairs. See [SHORTCUT.json](SHORTCUT.json).

The [CPU qualification](QUALIFICATION.json) found zero exact or near
collisions against the recorded frozen CE #242 mix and prior panel inputs and
keys under the pilot screen. The pinned native reader retained full target
supervision for all 576 train rows at 512 tokens. All 72 polarity pairs in
each language have identical raw token lengths. The pinned Qwen chat format
with thinking disabled and a 64-token generation allowance fits all 288
held rows at 512, with maxima of 334 English and 504 Ukrainian tokens.
See [CONTEXT.json](CONTEXT.json).

The synthetic registry phrasing isolates scope and answer polarity. It covers
a small set of dialogue settings and does not establish performance on ordinary
conversation or a training benefit. No model results informed the held design.

```sh
python reasoning-qa-polarity-scope-20261228/build.py
python -m unittest discover -s reasoning-qa-polarity-scope-20261228 -p 'test_*.py'
python reasoning-qa-polarity-scope-20261228/score.py \
  --key reasoning-qa-polarity-scope-20261228/data/held-key.jsonl.gz --reply-only
```

To score outputs, replace `--reply-only` with `--predictions PATH`. Each JSONL
prediction contains the public `id` and an `answer` string with the label on
the first nonempty line.
