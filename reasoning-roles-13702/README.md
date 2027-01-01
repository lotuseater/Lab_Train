# Requested versus incidental trait (board 13702)

Held diagnostic only. Keep all 20 rows of a world together and out of training.
12 independent generated scenarios, two languages, two requested sides and five forms.
Each graph has two facts and two signed rules. Each answer pair (true/false,
true/unknown, false/unknown) occurs in four worlds. Within each nonplain pair
the question exchanges two four-letter labels, preserving byte length and words.
First/last and early/late move the aside within two separate wording families.
English also changes voice between families. Byte matching does not guarantee
equal lengths under a pretrained tokenizer.

Run `python build.py NEW_DIRECTORY` and `python verify.py roles.jsonl.gz SOLVE`
with the line-oriented formal solver from probabilistic-learning-lab PR 6444.
The solver checks labels only. CC0-1.0.
