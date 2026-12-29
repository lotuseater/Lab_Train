# Handoffs after a partial correction

This public development diagnostic has 48 prompts in 12 original Ukrainian
and English situations. An initial plan gives a time and a place. Two
subsequent notes each propose changing one field. Only the approved note
applies. The requested handoff gives the resulting time and place plus
one standing instruction.

A pair swaps the approval labels while preserving the two notes, their
order and the word and punctuation multisets. There are four worlds in
each of three modes.

| Mode | Contrast |
| --- | --- |
| Time | Two competing times. The original place remains in force. |
| Place | Two competing places. The original time remains in force. |
| Cross | One proposed time and one proposed place. The other field must retain its original value. |

Always taking the first or last note gives 24/48 correct schedules and
zero complete pairs. Applying both in presentation order gives 16/48.
Keeping the initial plan gives 0/48. A state update on the authored
case and a separate parser of the visible note agree on all rows.
The lexical audit found zero collisions in 214,883 named prior rows
including frozen CE #242. All 24 pairs have equal full chat lengths at the
pinned 9B tokenizer, with maxima of 207 EN and 271 UK including a
96-token response reserve. [Manifest](data/MANIFEST.json) · [Audit](AUDIT.json)

## Full-response review

Score the final time, final place and standing instruction separately.
Accept ordinary equivalents such as a clear spoken version of a time.
A missing field fails its criterion. An answer that gives a competing
time or place as actionable, contradicts the approved correction later
in the response, alters the standing instruction, or asserts an
unsupported additional change has a material error. A brief explanation
that clearly identifies a value as discarded is acceptable.

Provide only the prompt to the model. Preserve the full raw response and
stopping reason. Give blind reviewers the prompt, response and rubric.
Keep mapping, checkpoint identity and stopping metadata with the
coordinator. Resolve disagreements separately and count the four
prompts as one world, with paired completeness by language and mode.
The panel stays outside CE and final confirmation. It uses a repeated
notice format and twelve independent situations. Independent human
review and model performance are unmeasured.

```sh
folder=ordinary-language-field-corrections-20261229
review=ordinary-language-source-handoff-20261229/review.py
python -B "$folder/build.py" --out /tmp/field-corrections-rebuilt
python -B -m unittest discover -s "$folder"
python -B "$review" prepare --input "$folder/data/input.jsonl" --key "$folder/data/key.jsonl" \
  --salt-file private-salt.txt --run base base.jsonl --run candidate candidate.jsonl \
  --cards review-cards.jsonl --mapping private-mapping.jsonl
python -B "$review" score --key "$folder/data/key.jsonl" \
  --mapping private-mapping.jsonl --grades adjudicated.jsonl \
  --criterion-names time place instruction
```
