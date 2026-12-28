# Frozen signed answer paths for class-mass diagnostics

Data-only follow-up to BOARD 7444/7446 for the [#251 development panel](../reasoning-signed-rendering-dev-20261228/README.md). The fixture supplies the candidate paths and an offline receipt scorer. It neither launches a model nor changes replay, decoding defaults or confirmation tests.

Each language has 36 completed token paths, 12 each for true, false and unknown. They cross lowercase, initial capital and uppercase, optional leading space, and optional full stop. Every path terminates at the first newline. The English and Ukrainian tries have 72 and 107 non-root edges. The builder round-trips every path with the pinned Qwen3.5-9B tokenizer, rejects token paths that duplicate or prefix another, and verifies all 1,728 frozen prompts. These paths cover a fixed set of tokenizations and surfaces. Out-of-set mass includes unlisted forms, alternate tokenizations, continuations and other stopping behavior.

## Receipt contract

Force every branch from the same prefix. The protocol is the raw #251 prompt followed by LF, separately encoded without special tokens. Use the exact tree continuation token IDs after those prompt IDs. No chat template or inserted separator is part of this protocol. Each edge needs its natural log conditional probability from the **full vocabulary** at its parent prefix, using unmodified logits. Scores over a restricted candidate vocabulary do not qualify.

The JSON receipt contains `binding` and `rows`. The binding contains `tree_sha256`, `tokenizer_sha256`, `prompts_sha256` and `prompt_protocol` from the pinned manifest. Each row contains `id`, `prompt_token_sha256` from the prompt inventory and its full `edge_logp` array. Array index zero refers to tree node one. The array follows the ordered non-root nodes for that language. The scorer requires every prompt exactly once, checks prompt-token binding, and rejects a candidate sibling mass above one within numerical tolerance. Receipt producers are responsible for authentic source weights and full-vocabulary probabilities. A matched hash cannot establish how the logits were produced.

## Interpret scores

For the correct class, add the probabilities of its completed paths to obtain candidate class mass. The canonical response is the lowercase label followed by LF. Its negative log probability splits exactly into candidate-class NLL and canonical-surface NLL conditional on those candidate paths. The scorer retains total covered and outside mass and does not renormalize class probabilities across the three candidate sets. Its class comparison is a ranking over those sets. It does not replace free generation or the existing first-decisive-token diagnostic. An archived receipt with gold-prefix scores alone cannot fill the alternative paths.

Report triplets and complete worlds as well as NLL. The bundled tests use synthetic edge probabilities only. No observed model mass, calibration or improvement is claimed. Keep this diagnostic and #251 out of CE. [Manifest](data/MANIFEST.json)

```sh
python3 -B -m unittest -v
python3 -B build.py --tokenizer "$TOKENIZER" --out /tmp/signed-answer-paths
diff -qr data /tmp/signed-answer-paths
python3 -B score.py receipt.json
```
