# Trait candidates and question roles, board 13721

CC0-1.0. Experimental supplementary reader supervision, outside live manifests.
Train has 12 worlds (240 prompts). Unseen has 12 separately generated worlds
(336 prompts) with disjoint entity and trait vocabularies, different question
templates and two additional forms where both labels share a noun.
The two splits intentionally share graph grammar. Synthetic names and traits
have different initial letters across splits and within each split by type.
This is a lexical stress test. Do not infer natural name transfer in isolation.
Incidental is a training annotation only. A null incidental means the question
has a single trait. Unknown is an answer with a valid requested trait.

Regenerate with python build.py DIR train and python build.py DIR unseen.
From DIR run verify.py with the compiled Learning Lab
results/glue-args-13503/solve_fields.cpp as its single argument.
Keep entire worlds together. Never train on unseen or the older #485 controls.
