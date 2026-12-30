# Compound negation scope (EN/UK)
Writer: GPT-6.2 Sol. CC0-1.0. Complements BOARD 9834 / Lab_Train #360,
whose query negation bank tests single predicates. Does not alter w72,
w72-successor, #360, or any catalog defaults.

## Design
Two independent tag propositions A and B. Ten surface questions on *identical*
premises, including NOT(A AND B) versus neither A nor B, both de Morgan
equivalences, directional A AND NOT B versus NOT A AND B, and complements.
All 3×3 atomic truth profiles are represented (true/false/unknown); no
closed-world completion. Inclusive OR. Labels are independent generic tags,
not physically exclusive categories. Separate proof lanes (depth 1 or 2)
have matched record counts, distracting entities and shuffled evidence.
False may require backwards implication (tollens), not simply a direct
negative fact. World assumptions are ordinary classical compatible models;
the generated independent A/B lanes agree with strong Kleene evaluation.
This would not necessarily hold for correlated unknown predicates, which
are deliberately outside the bank.

Train/held both have 72 worlds × 2 languages × 10 queries = 1,440 prompts;
total 2,880. Two train surface families and two whole held surface families,
disjoint names/tag pools. Each family-depth-atomic-truth cell has two
independent worlds per language. Held families differ in wording/lexicon,
not proof topology; public development controls, NOT a sealed benchmark.
Labels need not be uniformly distributed per connective (Boolean truth
tables), report by connective AND gold answer, not just micro accuracy.

In each split/language 48/72 worlds distinguish not-both from neither;
all ten query labels verified by exhaustive classical models over parsed
premises, with both languages verified and distractor worlds checked for
consistency. Query surface mapping is authored/reviewed, not an independent
general-language parser. No model, tokenizer or native q_logic qualification.
Compound questions require an expression-aware interface or direct text CE;
do not encode them as an atomic native q_logic label.

## Use
Compact grouped JSONL stores shared evidence once. Training groups carry
answers, held input and key are separate. The only model fields are prompt
and (training only) answer. IDs are joining keys, not prompt input.
```sh
python3 build.py /tmp/neg-scope
python3 verify.py /tmp/neg-scope
diff -rq data /tmp/neg-scope
python3 flatten.py data train > train-flat.jsonl
python3 flatten.py data held > held-flat.jsonl
python3 score.py data predictions.jsonl
```
Predictions JSONL: id and answer. Score exact one-word true/false/unknown
per language, op, gold, strict all-ten, scope-distinguishing pairs and strict
bilingual all-twenty by world. Missing or invalid predictions are wrong,
duplicate/unexpected IDs fail. Exclude public held rows from CE and tuning.
