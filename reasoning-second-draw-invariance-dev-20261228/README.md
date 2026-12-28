# Equal and changed answers for replacement twins

Separate bilingual development diagnostic following BOARD 8389. The
registered test #293 only has pairs whose correct answers change when the
procedure switches. This panel includes the complementary case with
equal answers. Keep #293 and its scoring protocol fixed.

Every world has two tile inventories with the same totals, numbers of
glazed tiles and numbers of square tiles. One inventory has exactly
independent markings. The other moves one tile count into or out of the
joint cell while retaining both marginal counts. The sign of that change
is balanced. Within each inventory, a swap of procedure names holds the
question, the inventory and the word and punctuation multisets fixed.

If A counts tiles with the observed first feature, B counts the queried
second feature, J counts their overlap, and N counts all tiles, switching
from replacement to keeping out changes the answer by
(AB − NJ) / (NA(N − 1)). The difference is zero exactly when AB = NJ.
The ground truth from this calculation is also checked by independently
enumerating ordered tile pairs after parsing every rendered prompt.

There are **128 worlds and 2,048 prompts**, with 512 pairs of each type
across the two languages and both conditional directions. The score
reports both-correct and changed-output rates separately for invariant
and changed pairs, as well as complete worlds. The first-line fraction
is compared by reduced value. Cluster uncertainty by world.

| CPU control | Invariant pairs both right | Changed pairs both right |
| --- | ---: | ---: |
| Always assume replacement | 512/512 | 0/512 |
| Force the correct changed-world adjustment on both inventories | 0/512 | 512/512 |
| Enumerate ordered tile pairs | 512/512 | 512/512 |

All 1,024 replacement pairs match pinned Qwen chat token length. With
a 64-token reserve, the maximum is 201 EN and 254 UK. The frozen-pool
pilot screen detected zero collisions across 204,131 named prior rows,
including #293 and #295. [Qualification](QUALIFICATION.json)

Delta is kept-out minus put-back, using rational arithmetic. The dev
scorer reports exact delta and correct sign separately from both answers
being correct. There are 512 zero, 256 positive and 256 negative pairs.
A pair with either response missing a valid probability fraction fails
the delta metrics. A common answer offset can preserve exact delta while
both answers are wrong. The self-test checks this distinction. The
existing panel crosses language and sign with one report wording per
language, so it does not isolate within-language paraphrase transfer.

The second control has access to the paired change by construction. It
demonstrates that requiring a changed output cannot solve the invariant
class even with the correct counterfactual correction elsewhere. This
does not measure model performance. Keep the set out of CE and final
confirmation. Totals exceed 120, so this release also differs numerically
from the ticket #293 panel and the worked library #295 add-on.

```sh
python -B reasoning-second-draw-invariance-dev-20261228/build.py
python -B -m unittest discover -s reasoning-second-draw-invariance-dev-20261228
python -B reasoning-second-draw-invariance-dev-20261228/score.py \
  --key reasoning-second-draw-invariance-dev-20261228/data/dev-key.jsonl.gz \
  --control always_replace
```

For evaluator output, use --predictions FILE instead of --control.
Prediction rows have an id and an answer. Send only prompt text and keep
the key and IDs outside generation. [Release manifest](data/MANIFEST.json)
