# Linking a person to the right assignment

This public development diagnostic has **48 prompts in 12 independent
situations**, in Ukrainian and English. A note gives a roster that assigns
task tags to two people and a separate table that explains what to do and
what to leave untouched or omit. The model writes one person's message.
Both people must follow an additional instruction.

Each pair swaps the two tags on the roster. The recipient, two task definitions,
their order, the shared instruction, and the word and punctuation multisets
remain fixed. The correct action and its limit both change. Editing, moving
supplies and sending files each contribute four situations. Recipient and
task order are balanced separately within each mode. Taking the first task
definition achieves **24/48** correct actions and **0/24** complete pairs.
Repeating one task for both variants has the same upper bound.

## Review whole messages

Return the full generated text and the stopping reason. Send reviewers the
blinded cards with the prompt, raw response and three checks. They should
accept equivalent wording. The three checks assess the assigned action, its
limit, and the shared instruction. Mark a material misassignment, reversal
of an explicit limit or contradictory instruction anywhere in the response
as critical. An omission fails its criterion. Merely copying both tasks
does not give the recipient a correct instruction.

For example, a message may correctly ask a colleague to replace the photo
and keep its caption, then incorrectly tell them to rewrite the caption in
a postscript. Grade the full output with the contradiction. The run name,
stopping information and key mapping stay with the coordinator. Reconcile
independent reviews before comparing checkpoints. Use the 12 situations
as independent units. The corpus is original and publicly released for
development. Keep it outside CE and final confirmation. A broader independent
editorial review and model scoring are pending.

## Reproduce

```sh
python -B -m unittest discover -s ordinary-language-assignment-handoff-20261229
python -B ordinary-language-assignment-handoff-20261229/build.py --out /tmp/rebuilt-assignment
folder=ordinary-language-assignment-handoff-20261229
review=ordinary-language-source-handoff-20261229/review.py
python -B "$review" prepare --input "$folder/data/input.jsonl" --key "$folder/data/key.jsonl" \
  --salt-file private-salt.txt --run base base.jsonl --run candidate candidate.jsonl \
  --cards review-cards.jsonl --mapping private-mapping.jsonl
python -B "$review" score --key "$folder/data/key.jsonl" \
  --mapping private-mapping.jsonl --grades adjudicated.jsonl \
  --criterion-names action scope shared_instruction
```

The existing blind tool accepts JSONL results with string id and answer and
optional stop_reason. The review files contain id, three criteria Booleans,
and a critical_error Boolean. The optional report names preserve the default
labels for the earlier source-handoff panel. A synthetic test marks the
other arm's action in a trailing sentence as fatal and computes the expected
loss of all complete pairs.

The qualification audit found zero lexical collisions among 212,275 named
prior rows, including frozen CE #242. All 24 prompt pairs have equal chat
token lengths under the pinned Qwen3.5-9B template. With a 96-token generation
reserve the maxima are 247 EN and 346 UK, all within 512. This is a lexical
screen and a context budget check. [Audit](AUDIT.json) · [Manifest](data/MANIFEST.json)
