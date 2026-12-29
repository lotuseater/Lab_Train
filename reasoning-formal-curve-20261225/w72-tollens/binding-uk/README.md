# Ukrainian person-binding quartets

This held-only companion renders the 400 English #336 prompts in Ukrainian.
The 100 shared worlds each have four variants and are balanced across
depths 1–5, four settings and five registers. Only the variant in which
both the supporting fact and the denial belong to the person in the
question is false. Every other variant is genuinely unknown. The
Ukrainian variants preserve the same word, name, sign and punctuation
multisets within each quartet.

Use the Ukrainian held input alone for generation and keep the complete
literal reply. The scorer accepts the requested Ukrainian verdicts, with
optional final punctuation consisting of a single period. It reports
balanced false/unknown accuracy and complete quartets. Always answering
“невідомо” gets 300/400 rows, 0.50 balanced accuracy and 0/100 complete
quartets.

For comparison across languages, match each Ukrainian key's `source_id`
to the English held ID and aggregate paired outcomes by `world_id`.
Count the 100 shared worlds once in any resampling. The manifest pins the
three unchanged English inputs and the new outputs. These rows are
held-only and add no training examples.

Independent truth tables recover every verdict and all English
countermodel counts after translating the identifiers. The pinned
C++23 engine solves 400/400; the token-boundary checks pass and all
100 quartets have matched prompt token lengths (maximum 429 with the
64-token reserve). The current B2 word-grounding code uses byte-wise
alphabetic checks and rejects Cyrillic traits. Use this companion for
text evaluation; native B2 word grounding is unqualified.

```sh
dir=reasoning-formal-curve-20261225/w72-tollens
python -B "$dir/binding_uk.py" build --out /tmp/tollens-binding-uk-rebuilt
python -B "$dir/binding_uk.py" score --predictions ukrainian-replies.jsonl
python -B -m unittest discover -s "$dir"
```

For native engine and token-boundary verification, emit fixtures with
`qualify.py --binding --data "$dir/binding-uk" --tokenizer … --template …`
and pass them to the compiled parent `native_check.cpp` with
`--engine-only`. [Manifest](MANIFEST.json) · [Qualification](QUALIFICATION.json)
