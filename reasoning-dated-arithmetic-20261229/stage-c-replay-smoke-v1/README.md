# Stage C dated replay — 96-row diagnostic pack v1
Derived only from the unchanged `../data/train.jsonl.gz` of Lab_Train #330.
Each directory has exactly 96 rows, four complete train groups selected by
SHA-256 order, 48 English and 48 Ukrainian. Prompt/response, ID, group,
language, topic, order and supervised tokens are the same across arms.
Full carries the typed dated history; pruned physically removes events
after the observation cutoff; absent explicitly has null history.
24/96 histories differ physically, but visible events agree. None of the
files contains held rows, held keys, gold records or diagnostic scores.
Responses are exactly the original training responses.

`manifest.json` pins the source and three compressed file digests.
The file name `train.jsonl.gz` within each arm is the Native formal-stage-c
driver replay-pack contract; these are NOT ordinary general-text packs.
A consumer must pass the matching `--dated-replay-sha256`, read every row
(stride 1, no group sampling), and verify complete prompt/response tokenization
with the actual Qwen tokenizer before choosing the replay token budget.
Do not use ordinary mix4/topics21 modes, or expose future history to the
host before the dated reader. Do not train on held inputs.

Regenerate using the exact Learning Lab #5095 merge
`5cee46a14ee22ad62c3823d47319d223be433f08`,
`results/dated-notice-projection-1229/replay_pack.py` and its pinned C++ audit,
following `results/dated-replay-1229/README.md` (--groups 4).
Rename each generated arm to the corresponding train.jsonl.gz.
The same generation environment produced byte-identical gzip repeats.
Six matched three-update tiny CPU runs verified causal invariance in
Learning Lab #5120; this is an implementation smoke, not representative
training data or a claim of Qwen quality.
