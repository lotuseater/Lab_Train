# Proof by cases across two possible plans

This fixed held panel contains 480 prompts in 60 worlds. Each world
describes a civilian setting with exactly one of two plans in effect
and no evidence of which one. Each plan triggers a chain of conditional
rules. The response gives a signed consequence under Plan A, one under
Plan B, and the overall verdict. If both branches yield the same sign
that verdict is true or false. When the signs differ, either truth value
is possible and the overall verdict is unknown.

A world has four sign configurations (both true, both false, or either
mixed ordering) in each of Ukrainian and English. Flipping a branch
also flips a terminal rule on an unforced marker. This preserves the
graph, premise order and word and punctuation multisets. Branches use
one to five rules to reach their signed consequence. All branch-depth
pairs are balanced across the four domains. The scorer reports depth
by the longer branch, so that summary has depths two through five.
There are 120 true, 120 false and 240 unknown overall verdicts.
Report verdict accuracy by class beside overall accuracy.

The latent evaluator follows each assumed plan to its shortest signed
consequence. A separate reader parses the visible text as propositional
clauses and checks satisfiability with either conclusion, both globally
and under each plan. They agree on all rows. The CNF check also passes
a separate test against complete truth-table enumeration. Unknown rows
have models for both signs, and every individual plan has one forced sign.

Only checking Plan A or only checking Plan B gets 240/480 overall
verdicts and zero complete four-arm sets. Always answering unknown
also gets 240/480 overall verdicts. These analytic baselines measure
the overall verdict field. A complete response requires both case
consequences and the aggregate verdict, with three lines in the requested
language. Score the full raw response, count worlds once and keep the
key and prompts outside training. Deliver only `prompt` to the model.

The named-source lexical audit found zero collisions across 217,075 rows,
including frozen CE #242 and #326. All 120 language quartets have equal
wrapped chat lengths at the pinned 9B tokenizer. Maxima with a 64-token
response reserve are 322 EN and 418 UK.

This panel uses explicit exclusive alternatives, one domain per vignette
and conditional chains without cycles. Its purpose is to test this
particular proof operation. Model performance is unmeasured.
[Manifest](data/MANIFEST.json) · [Qualification](QUALIFICATION.json)

```sh
folder=reasoning-proof-by-cases-20261229
python -B -m unittest discover -s "$folder"
python -B "$folder/panel.py" build --out /tmp/case-proof-rebuilt
python -B "$folder/panel.py" score --key "$folder/data/held-key.jsonl.gz" \
  --predictions predictions.jsonl
```

Predictions contain `id` and `answer` strings. See `audit.py --help` for
the pinned lexical and context check inputs.
