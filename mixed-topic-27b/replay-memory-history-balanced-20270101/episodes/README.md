# Token-exact episodes for the balanced history replay

BOARD 13402. This index describes all 800 history rows in the pinned #439 training bank. Its 2,400 ordinary and math replay rows remain ordinary replay. Every episode keeps its original language and replay ordinal. No text is copied into the index.

The history ends immediately after the last newline before the question. Bytes count UTF-8 from the start of the prompt. Token positions are zero-based, half-open, without added special tokens. The prompt IDs equal independently encoded history IDs followed by independently encoded query IDs. The answer IDs use the Stage C text-reader convention of separately encoding newline plus the response. Episode records provide the prompt boundary and complete answer span in this concatenated token stream. The query is always the final line.

`donor_id` and `donor_ordinal` name the opposite history in the same group. The relation is reciprocal. Both episodes have byte-identical questions and equal question token IDs. Both have different history and answer IDs. Each `history_dependent_token_spans` entry marks a whole numeric answer field whose gold value changes under this donor. Field 0 is the first requested total and field 1 is the second. Fixed answer wording and unchanged numeric fields are outside the mask. SHA-256 for query and answer token IDs uses compact ASCII JSON arrays of decimal token IDs.

The checked 400 pairs account for 2,106 changed-field answer tokens per epoch (1,046 EN and 1,060 UK). They represent **3.55%** of the bank's 59,356 answer tokens. The **24.55%** in the bank receipt counts complete answer spans for history-dependent tasks. A requirement of 15% on the stricter changed-field definition would require 8,904 tokens at this denominator and remains unmet. The index leaves the training loss, schedule and pack unchanged. It enables a future isolated history/query intervention and supplies no evidence of retained state.

The index inherits the bank's checked exclusions and use terms. Its manifest pins the original #439 manifest and all tokenizer and index artifacts. Native readback verified 4,800 exact round trips, complete donor mappings, and changed-field slices for every episode.

To rebuild, use Python 3.12 and Tokenizers 0.22.1.

```sh
python -B build_episode_index.py ../data/train.jsonl.gz TOKENIZER_DIR/tokenizer.json rebuilt.jsonl
cmp rebuilt.jsonl episodes.jsonl
g++ -std=c++23 -O2 -I LAB_NN_INCLUDE -I NLOHMANN_INCLUDE encode_native.cpp -lpcre2-8 -o encode_native
python -B verify_episode_tokenizer.py ../data/train.jsonl.gz episodes.jsonl ./encode_native TOKENIZER_DIR
```

Pass an absolute executable path or one that resolves on PATH when invoking the verifier.
