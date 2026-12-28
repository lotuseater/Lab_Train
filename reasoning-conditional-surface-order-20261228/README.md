# Textual order and implication

A separate held diagnostic for BOARD 8038. On each card, two windows
each show either 2 or 7. A rule relates their readings. One observation
and the question stay fixed while the rule is rendered three ways.

- If A, then B.
- B whenever A.
- A only if B.

All three express A implies B. In the second, B is mentioned first.
In the third, B is necessary for A. Reversing the implication's operands
changes the verdict in every matched direction pair. Rephrasing the same
implication leaves the verdict fixed. Forward application and contraposition
give decisive answers when licensed. The other cases admit both Boolean
completions of the query and are unknown.

The public test has **2,304 prompts in 48 new worlds**, with 576 true, 576
false and 1,152 unknown. The renderings, two directions, complementary
observations, two queries and both languages share one world identity.
The generator checks a direct case rule against independent enumeration
from the visible text for every row. Manifests pin all released bytes.

The shortcut that treats the first mentioned window as the antecedent
gets **1,536/2,304**, including **0/768** on the conclusion-first form.
It gets no complete bilingual world. [Shortcut report](SHORTCUT.json)
The frozen-pool lexical screen found zero collisions against 207,171 named
prior rows, including #242. [Overlap report](OVERLAP.json)
All prompts fit 512 tokens with 64 reserved in the pinned Qwen chat
configuration. The maximum with reserve is 145 EN and 190 UK. [Context](CONTEXT.json)

Use prompt text only and reset state on each row. Keys and metadata stay
outside the model, and the same fixed input order applies across all arms.
Report both-correct direction and wording pairs separately and cluster any
uncertainty by world. This held diagnostic tests controlled single-rule
phrasing. It does not estimate deep proof or ordinary-language performance.
There is no training split or model evidence. Continue reporting #278 and
#285 separately.

```sh
python -B reasoning-conditional-surface-order-20261228/build.py
python -B -m unittest discover -s reasoning-conditional-surface-order-20261228
python -B reasoning-conditional-surface-order-20261228/score.py \
  --key reasoning-conditional-surface-order-20261228/data/held-key.jsonl.gz --position-only
```

For model predictions, replace --position-only with --predictions PATH.
Each prediction JSONL row contains id and answer.
