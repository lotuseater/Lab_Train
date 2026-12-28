# Bilingual payment ledger: alias resolution and required records

A civilian reasoning candidate for BOARD 7558, 7561, 7563 and 7571. Find the owner by an active alias link, then read one payment or add two. A shared alias can be ambiguous. An alias can have no active link because it was never listed or because its links were withdrawn. A uniquely identified owner can still have a missing required amount.

Each world has five queries over identical facts, a 2×2 crossing of one alias-link withdrawal and one payment withdrawal, and English and Ukrainian renderings. Each withdrawal changes one status in one statement. Every owner has two personal aliases, and there is at least one unrelated owner. The shared alias has different active owners or no active owner depending on the scenario and arm. Return the status, amount and exact supporting payment IDs. Refusals use a dash for amount and payment IDs.

| Split | Worlds | Rows | Owners | Settings |
| --- | ---: | ---: | ---: | --- |
| Candidate CE | 48 | 1,920 | 3 | Workshop, library |
| Public held | 24 | 960 | 4 | Museum, garden association |

The held split has distinct alias and owner vocabularies, different payment record wording and 540 known, 72 ambiguous, 216 no-link and 132 missing-amount rows. A set-based reference and a separate SQL query over the reparsed prompts agree on every row. Treating every withdrawn link and payment as active gets 744/960 exact rows, zero of 96 verdict-changing link pairs, zero of 132 answer-changing amount pairs and zero complete worlds. A verdict and amount alone do not satisfy a known answer if the support IDs are wrong.

Feed only `data/train.jsonl.gz` to CE. Give the model only the `prompt` field from `data/held-input.jsonl.gz`. Use an evaluation context that holds the entire prompt and answer allowance. The 493-token maximum raw held prompt leaves little room at 512. Score with the separate held key. Prediction rows are objects with `id` and `answer`. Evaluate status, amount and payment evidence individually, both-arm correctness by intervention and complete worlds. This synthetic bank diagnoses routing and bounded arithmetic.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/alias-ledger-split
diff -qr data /tmp/alias-ledger-split
python -B score.py --key data/held-key.jsonl.gz --predictions predictions.jsonl
python -B score.py --key data/held-key.jsonl.gz --ignore-withdrawals data/held-input.jsonl.gz | cmp - SHORTCUT.json
```

The manifest records provenance, splits and hashes. The qualification report records the named overlap and tokenizer checks and the native Stage C train reader at 512. Run `qualify.py --help` with the pinned [#242 baseline inputs](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). The held key and synthetic scoring controls remain outside CE.

For a separate cross of payment number, alias type, and the two withdrawal mechanisms, see [the slot control](../reasoning-alias-slot-control-20261228/README.md).
