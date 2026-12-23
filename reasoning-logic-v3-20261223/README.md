# reasoning-logic-v3-20261223: logic chains and the panel's branch worlds

Logic questions with their exact statements (`formal`, `statements`, `question`), as in
[reasoning-logic-v2-20261222](../reasoning-logic-v2-20261222/README.md), plus **branch worlds**: three branches of rules
from three roots, the root told of the asked person picks the branch; one branch ends in the asked trait, one in its
negation, one is cut before its last rule. Links take a second condition held by the asked person (r_and) with
probability 0.3, and a closed second condition (held by nobody) off the answer's branch with probability 0.1.

Why: a graph specialist trained on logic-v2 scored 0.99-1.00 on its own long split but 0.41 on the Lab panel's logic
problems as the 2B wrote them, even on writes exactly equal to the gold ones. The panel's worlds have about 6 facts about
the asked person (logic-v2 train: 2.3) and 4 two-condition rules (0.4). Built by `build.py` (no text written here;
sentences from the Lab's taught and held-out wordings, answers from `panel.solve`), with every panel logic structure of
seeds 0-3 (1,130) excluded by the logic-v2 structure hash.

| split | rows | worlds | depth |
|---|---|---|---|
| train | 20,000 | half chain (1-5 rounds), half branch (2-5 rules) | |
| dev | 512 | same mix, structures not in train | |
| words | 512 | same mix, held-out wordings | |
| long | 512 | branch, 6-9 rules per branch | |
| v2long | 512 | chain, 6-9 rounds | |

Baselines (majority, logic-v2's orphan rule) stay at 0.33-0.37 on every split (MANIFEST.json).

**First use (23 Dec, local, one seed, graph specialist dim 64, 6000 updates):** at 16 steps, dev 1.00, words 1.00,
v2long 1.00, long 0.89; on the 2B's 368 exactly right panel writes 0.99 (graph trained on logic-v2: 0.41), on its 631
parsed writes 0.73 (0.38).

    python build.py --lab /path/to/probabilistic-learning-lab [--train 20000 --tests 512 --seed 0]
