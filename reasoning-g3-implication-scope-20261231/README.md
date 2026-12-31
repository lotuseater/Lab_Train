# G3 implication sign, negation scope and clause order

This train-only supplement addresses BOARD 12685 and main-repo #6233. The historical readout localized most sign errors to two surface forms. This corpus uses freshly authored binary-state descriptions, with a different vocabulary and formal worlds from the evaluation panels.

Each world and language crosses the same controlled implication across two semantic signs, two explicit-negation settings, and two clause orders. A second query changes only the file identifier to one without the required condition. Two unrelated background implications and both file facts remain fixed in all 16 variations. The position of the controlled rule varies across worlds. Each prompt states that its indicators have exactly two mutually exclusive states. That makes “not off” equivalent to “on” and “not on” equivalent to “off”. In Ukrainian, the corresponding pair is “не вимкнена” and “не увімкнена”. All explicit negation scopes over the consequent's binary state. There is no nested negation or negated antecedent in these templates.

There are 128 worlds and 4,096 rows. The 64 language × state vocabulary × sign × explicit negation × clause order × query-binding cells each have 64 rows. Each language has 512 true, 512 false and 1,024 unknown responses. The unknowns come from lack of a binding for the condition in the queried file. For each language and world, any controlled-rule sign classifier invariant to the difference between the two state words within a fixed negation/order cell gets at most half of the signs correct. These templates isolate scope and order in two binary vocabularies. They do not represent general language coverage.

## Native use

Use the complete 32-row bilingual world as the grouping unit. Feed only `prompt` as input, retaining metadata for audit. Statement targets preserve canonical antecedent/consequent order in all pairs. Use the full `statements`, `statement_ends`, `question`, `question_end` and `formal` targets for parse supervision, with offsets in UTF-8 bytes. EN and UK counterparts use identical formal targets. Native B2 read 2,048 answer tokens per language with zero skips. A future matched qualification can keep the baseline and existing readout fixed, match answer-token budgets and report sign, ordered roles and joint full parse by cell.

For the distinction in BOARD 12688, keep strict ordered-role exactness separate from semantic equivalence. Under these Boolean constraints, exchanging the arguments of a negative exclusion preserves its truth table, while exchanging the arguments of a positive implication changes it. The independent verifier checks both properties. A single answer label cannot establish equivalence; any semantic readout should compare all queries in a consistent world. The corpus retains the authored direction in the gold parse.

The independent verifier parses the rendered bilingual text, checks the state convention and all factorial coordinates, and exhaustively enumerates Boolean models under the decoded premises. It agrees with the Native formal engine on all 4,096 rows. It also checks that the formal serialization is invariant under order and explicit-negation rewrites for fixed semantics. The overlap audit checks exact normalized worlds, formals, prompts, premises and clauses against readable pinned G3 training banks and #415/#416. #417 remains sealed and is excluded from this audit.

```sh
out=$(mktemp -d)
python -B build.py --out "$out"
diff -qr data "$out"
python -B verify.py | cmp - AUDIT.json
python -B overlap.py | cmp - OVERLAP.json
```

Original synthetic training material under CC0-1.0. See the data manifest for the pinned SHA-256.
