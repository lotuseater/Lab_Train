# Person binding in conjunctive modus tollens

This held-only companion implements BOARD 9980 with 400 English prompts
in 100 original worlds. Each quartet fixes a question about one person.
The location of a supporting fact and the location of a denial move
independently between that person and another person. Complementary
irrelevant facts move the other way, preserving the word, name, sign
and punctuation multisets and the statement slots. Statement order and
the question stay fixed within a quartet.

At depth one, the rule is A and B imply C. Asking about A is settled as
false only when B and not-C both belong to the person asked about. The
three other cases admit models for both truth values. At larger depths,
the conjunctive rule feeds a chain of positive implications before the
terminal denial. There are 20 worlds at each depth from one to five,
crossed with four settings and five held wording registers.

Explicit truth-table enumeration gives models for every variant. At
depth one the counts for the three relevant traits on both people are
7, 9, 9 and 7 under the two owner switches. The complementary irrelevant
facts multiply these counts by four. The pinned native formal engine
and B2 pointer layout agree on 400/400. All 100 quartets have equal
pinned chat lengths. The longest held context is 240 tokens including
64 reserved for the reply. [Manifest](MANIFEST.json) ·
[Qualification](QUALIFICATION.json)

The fixed quartet design has 100 false labels and 300 unknown labels.
The scorer gives false and unknown equal weight in balanced accuracy
and reports complete quartets by depth. An always-unknown baseline or
a rule that reads only one of the two owners gets 300/400 individual
answers and completes zero quartets. Keep the four variants together
for any uncertainty analysis.

Feed only `held-input.jsonl.gz` to the model and store the full literal
reply. `held-key.jsonl.gz` provides verdicts and control factors for
scoring. `oracle-records.jsonl.gz` separately carries formal records,
pointer spans and truth-table model counts. The worlds and newly
authored forms are held-only. No model run.

```sh
dir=reasoning-formal-curve-20261225/w72-tollens
python -B "$dir/binding.py" build --out /tmp/tollens-binding-rebuilt
python -B -m unittest discover -s "$dir"
python -B "$dir/binding.py" score --key "$dir/binding/held-key.jsonl.gz" \
  --predictions predictions.jsonl
```

For native verification, use the parent folder's checker and pipe in
`qualify.py --binding --data "$dir/binding" --tokenizer ... --template ...`.

[Ukrainian companion with paired English IDs](../binding-uk/README.md)
