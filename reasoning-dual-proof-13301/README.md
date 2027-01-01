# Parallel and shared proofs

Synthetic EN/UK tasks, CC0-1.0. Run python3 generate.py, python3 check.py and sha256sum -c SHA256SUMS with Python 3.11 and zlib as used by the lab. The second script checks the rendered prompts and byte offsets, recomputes signed paths, checks edit distance in rules and verifies that evaluation names are disjoint from training.

Use **one** training alternative. Each contains the same 256 world IDs and 512 rows with the same answer labels and statement counts in order. Each world has a decided and an unknown view. In single, the decided view has one live path. In mixed, half the worlds have two live paths. In trunk, half have a common first step before the fork, crossed with one or two live branches. A shared edge replaces an irrelevant edge, so trunk also changes the number of reachable variables. The unknown view breaks both paths or the necessary shared step. A break reverses an implication in place. The number of statements never reveals which edit occurred. Control arms overlap by design. Do not pool them.

Only prompt text is input to a language model. Stage A consumes formal records alone. For B2 keep byte boundaries and answer suffixes intact. The edit label and pair index are evaluation metadata. The localized prompts use artificial names. Negative terminal rules explicitly deny a trait. Broken proofs with no other support give unknown. Training branches use 2–4 steps before counting any common first step.

Keep **all** of held out of training. Put its files beside the chosen train.jsonl.gz in a private working directory for Stage A. Enable --extra cut_dev,reroute_dev,cut_long,reroute_long. Pair indices are zero based and local to the corresponding original file.

| Family | Original | cut | reroute |
|---|---|---|---|
| dev | Two independent five-step proofs | One branch reversed internally or at its start, answer preserved | Both branches broken, unknown |
| long | One common step then two five-step branches | Common step broken, unknown | Irrelevant rule reversed, answer preserved |

Each original family has 128 held worlds with different names. File prefixes follow the existing paired scorer. The edit field specifies the actual intervention. These are research alternatives for qualification, outside the frozen #432/#6375 banks. No scheduled job is changed.
