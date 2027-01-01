# Direction and paraphrase groups

CC0-1.0 synthetic EN/UK reader tasks. Run bash build.sh in this folder to regenerate, verify the groups and reproduce the compressed digests. Tested with Python 3.11+ and GNU gzip. Four consecutive examples share a world. The focus rule has both directions, each with antecedent-first and consequent-first wording in randomized view order. The other statements, roles, byte spans of text content and question stay fixed. Positions in bytes can move. The two facts seed different people. Reversing one edge breaks the queried path. A false entailed bit means lack of entailment, never explicit negation.

* train and varied are alternatives of 256 worlds (1024 rows) each. Half the worlds in varied receive additional rule templates. Keep the same order and labels when comparing. Do not concatenate them as independent examples.
* dev uses familiar constructions with new names, four rules. long mixes held wordings into eight rules. confirm uses new six-rule worlds and separate cue recombinations after the long-panel exploratory test. Each has 128 worlds (512 rows), evenly divided between languages. Keep all three out of training.
* The formal field contains the target records, statement_ends are UTF-8 byte offsets. The C++ reader consumes prompt and boundary information. Training uses target records and a zero-based focus index for the optional paired penalty. entailed is checked independently by forward chaining and never supplied to the model.

These are parsing fixtures for the glue experiment, not registered Native answer-generation banks. No existing held panels were read to build them.
