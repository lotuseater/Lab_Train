# Direction and paraphrase groups

CC0-1.0 synthetic EN/UK reader tasks. Run bash build.sh in this folder to regenerate, verify the groups and reproduce the compressed digests. Tested with Python 3.11+ and GNU gzip. Four consecutive examples share a world. The focus rule has both directions, each with antecedent-first and consequent-first wording in randomized view order. The other statements, roles, byte spans of text content and question stay fixed. Positions in bytes can move. The two facts seed different people. Reversing one edge breaks the queried path. A false entailed bit means lack of entailment, never explicit negation.

* train and varied are alternatives of 256 worlds (1024 rows) each. Half the worlds in varied receive additional rule templates. Keep the same order and labels when comparing. Do not concatenate them as independent examples.
* dev uses familiar constructions with new names, four rules. long mixes held wordings into eight rules. confirm uses new six-rule worlds and separate cue recombinations after the long-panel exploratory test. Each has 128 worlds (512 rows), evenly divided between languages. Keep all three out of training.
* The formal field contains the target records, statement_ends are UTF-8 byte offsets. The C++ reader consumes prompt and boundary information. Training uses target records and a zero-based focus index for the optional paired penalty. entailed is checked independently by forward chaining and never supplied to the model.

These are parsing fixtures for the glue experiment, not registered Native answer-generation banks. No existing held panels were read to build them.

## Formal B2 train inputs

Run `python3 export_b2.py && sha256sum -c B2SUMS` to reproduce the train-only exports from the pinned fixtures. Select **one** of these additions to an existing bank, retaining its existing evaluation splits.

* `b2/varied/train.jsonl.gz` is the candidate from [the CPU comparison](https://github.com/lotuseater/probabilistic-learning-lab/pull/6361).
* `b2/train/train.jsonl.gz` is its matched control. Same 256 groups and IDs, four consecutive views per group.

Each contains 512 true and 512 unknown labels. The open-world engine cannot infer false from a missing path. The export appends a localized answer cue after the UTF-8 question boundary. Only prompt text is model input. Keep group metadata and gold fields out of features. These are four-rule positive chains with a limited label distribution, unsuitable as a standalone general logic curriculum.

Local check using formal_stage::read_split and the Qwen tokenizer (SHA256 5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42) accepted all 1024 rows per alternative without skips. All answers matched C++ solve. Prompt totals were 85,205 tokens for control and 89,437 for varied. The first 32 rows of each passed four InputGlue updates with random features. These checks do not qualify a host checkpoint. Scheduling and Native bank selection remain separate.
