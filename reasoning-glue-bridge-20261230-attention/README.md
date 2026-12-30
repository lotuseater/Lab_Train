# Paired reference evaluation for attention comparisons

Evaluation only. Run python3 generate.py alongside the sibling semantic directory
from Lab_Train #407. Use that directory's train.tsv unchanged. Here the document
seed is 7810 and each panel has 256 two-query worlds. Fields are query, target
person and trait indices, alternate person and trait indices (zero based), text.
The indices are labels only. See the sibling README for the controlled lexicon.

Keep chain and swap aligned. Require both queries in both versions to count a
world as solved. bare removes the intermediate report separator. novel withholds
both sides of a synonym mapping. These panels share templates and some worlds.
Do not pool them as independent trials or use them as training data.
