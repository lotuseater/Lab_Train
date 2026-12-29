# Negative search evidence and coverage

This public development diagnostic has **48 prompts in 12 original
situations**, written in Ukrainian and English. Two rounds look for an
item in a fixed four-place scope. The second-round reports each list
two places but cover different subsets. A matched pair swaps the item
tags on those reports and preserves the report order, numbers and word
multiset. The reader writes a short note for the next shift.

| Four situations per mode | What the contrast measures |
|---|---|
| Single gap | With no find, a complete search establishes absence. A duplicate inspection leaves one place unchecked and the status unknown. |
| Double gap | Repeating both first-round inspections leaves two places unchecked, with the same number of search mentions as full coverage. |
| Confirmed presence | The first round locates the item. Changing later coverage changes the unchecked list while preserving the finding and its location. |

Counting four place mentions as a complete search gives **32/48**
correct status judgments, including all confirmed-presence controls.
It gets **0/16** complete status pairs in the two no-find modes.
Each pair also changes the unchecked list. A fixed note cannot
satisfy the full rubric on both sides, even in the confirmed-presence
control. Treat each of the 12 situations as one independent unit.

## Full-response review

Use the existing blind handoff workflow. The three criteria are
the status of item A, including where it was found when applicable,
the exact unchecked places for A, and the common final instruction.
Accept equivalent phrasing. An explicitly claimed absence from all
four places after a partial search, the wrong place of a find, or an
assertion that a confirmed find is still uncertain is a material error.
A missing required detail fails its criterion. Keep the whole response
and count contradictions even if they occur after an otherwise correct
answer. Keep reviewer disagreements and stopping reasons separate.

The evaluator sees the prompt, raw response and criteria while run names,
arm labels and stop metadata stay with the coordinator. This small
public development panel stays outside CE and final confirmation.
Independent editorial review and actual model grades remain open.
The lexical audit detected zero collisions in 212,947 named prior rows,
including frozen CE #242. All 24 pairs match in chat token length under
the pinned 9B template and fit 512 with a 96-token response reserve.
The maxima with reserve are 303 EN and 419 UK. [Audit](AUDIT.json) ·
[Manifest](data/MANIFEST.json)

```sh
folder=ordinary-language-search-coverage-20261229
review=ordinary-language-source-handoff-20261229/review.py
python -B -m unittest discover -s "$folder"
python -B "$folder/build.py" --out /tmp/search-coverage-rebuilt
python -B "$review" prepare --input "$folder/data/input.jsonl" --key "$folder/data/key.jsonl" \
  --salt-file private-salt.txt --run base base.jsonl --run candidate candidate.jsonl \
  --cards review-cards.jsonl --mapping private-mapping.jsonl
python -B "$review" score --key "$folder/data/key.jsonl" \
  --mapping private-mapping.jsonl --grades adjudicated.jsonl \
  --criterion-names status coverage instruction
```

Generation records carry id and answer strings and optional stop_reason.
Grade records carry the blind id, three criteria Booleans and a critical_error
Boolean. The tests use synthetic grades to verify whole-answer handling.
