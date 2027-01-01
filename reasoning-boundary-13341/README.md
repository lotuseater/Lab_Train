# First statement and whitespace controls

Synthetic EN/UK reasoning, CC0-1.0. Derived from [#434](https://github.com/lotuseater/Lab_Train/pull/434). Keep the sibling reasoning-fork-13320 directory for generation and validation. From here run python3 generate.py, python3 check.py and sha256sum -c SHA256SUMS (Python 3.11). Synthetic small-host experiments only. No change to selected training manifests.

Use one training file only. The reference is #434 train/train.jsonl.gz. Each alternative preserves the 512 IDs, answer labels, rule sets, queries and training order. Rotation cycles the statement list by a seeded nonzero shift on the three edited views of each world, leaving the base view alone. Mix adds a single ASCII space to two of each world's four prompts. Both combines these transformations. The deterministic padding schedule alternates by world and view, so it may correlate with specific combinations of language and edit. Do not treat it as an independent randomized intervention. Train with the prompt and normal boundaries. Formal records and answers are supervision only.

Keep the entire held directory out of training.

* probe crosses the same queried terminal rule at first, second and last statement, no leading space or one, positive or negative, direct or reversed wording. Sixteen new worlds, eight per language, evenly split between depth 3 and 5. Only the focal rule changes polarity. The question and all other statements stay fixed in relative order.
* retention concatenates the earlier 192 examples of #6399 unchanged. Take the first 16 per file in shared then independent, dev then long, original then cut then reroute order.
* padded is a held-only counterpart to all 768 source rows in that same order. It overlaps retention. Original split labels and pair indices refer to the original files, never to the concatenated order. Align by source ID after dropping the appended -pad suffix. No double edits are included.

The paired whitespace intervention changes the token sequence, absolute positions and available left context together. It does not establish which mechanism is responsible. Probe worlds reuse the training alphabet.

The follow-up focus arm targets the difficult first statement directly. Run python3 focus.py after generating the other arms. In two of the four views of each training world, move one randomly chosen rule concluding the queried trait to the front. Render it once per view, direct in one view and reversed in the other. Each language × sign × wording cell has 32 designated examples. Rotate the designated view types every 16 worlds. The remaining 256 rows are unchanged. This intervention changes the association between first position and query relevance. Evaluate possible shortcuts on untouched prompts. Use this arm separately.
