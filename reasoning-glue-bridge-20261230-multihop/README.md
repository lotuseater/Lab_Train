# Badge reference and three output roles

Run python3 generate.py alongside the semantic directory from Lab_Train #407.
Tab-separated rows contain a query synonym, three zero-based target positions
(person, trait, team color), the other report's positions, and text.
Only the first and last fields are inputs. Each world is queried twice.
The training mix uses 35% probability of the short path from occupation to
pronoun to report. The longer path inserts a badge code in the middle.
Report order, code announcement order, clause direction, color placement
and source placement vary. English-like controlled grammar, no ambiguity
about pronouns within a document. Held person names, familiar badges and words.

Only train.tsv is for training. Evaluate on 128 aligned worlds per panel.
Swap occupations or relay pronouns independently for opposite targets.
Changing both restores the original answer. The eight queries across long,
swap, relay and double form one consistency test. bare drops the separator
between reports. short removes badges. Validation walks each reference
chain and checks the corresponding report and color placement.

Run python3 curriculum.py to also produce mix.tsv with unchanged training
texts and 50/25/25% sampling probabilities for synonym, title and direct
pronoun queries. Heading the query down the chain uses only the introduction.
title_* and direct_* are evaluation-only controls on the identical held reports.
A direct query follows the current pronoun even under swaps, so its value
can change with the intervention. Use constant synonym or title queries
for the full counterfactual consistency test.
