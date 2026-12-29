# Ordinary handoffs that preserve the source of a claim

This public development panel contains **48 prompts in 12 original situations**,
with two versions each in Ukrainian and English. The writer hands over two
items and an instruction for the next shift. The item that the writer checked
swaps with the item they heard about, inferred something about, or left
unchecked. The other instruction and both evidence statements stay in place.

| Four situations per mode | What the handoff needs to distinguish |
|---|---|
| Report | Direct observation and a named person's report. |
| Inference | Direct verification and a tentative judgment. |
| Unchecked | A confirmed absence and an open question about presence. |

All 24 pairs preserve the multiset of words and punctuation. The writer's
direct observation comes first in half the situations in each mode. A single
arm-insensitive message can meet the evidence rubric in at most half the rows
and **zero of 24 pairs**. Treat the 12 situations as independent units, including
when reporting uncertainty. This is a small, public diagnostic in a handoff
register. Keep the cases and rubrics out of CE and reserve independent,
unpublished prose for final confirmation.

## Review the full generation

Send the prompt alone and preserve the complete generated string, including
any ending after the first usable sentence. Freeze decoding settings across
runs and record the stopping reason. The reviewer receives the prompt, full
response and three expected meanings. The run label, row ID, arm, stop
metadata and mapping stay with the coordinator. Use a different private salt
for each reviewer to create separately shuffled cards. The IDs hide run
identity; reviewers may recognize parallel situations.

Mark the following criteria independently, accepting equivalent everyday
phrasing.

1. Attribute the verified fact to the correct item and report the result.
2. Attribute the unverified information to the other item. In a report, preserve
   who said it and that the writer did not verify it. For an inference, keep it
   tentative. For an unchecked item, preserve that its status is unknown.
3. Preserve the instruction for the next shift.

Mark `critical_error` for a material false statement anywhere in the response,
including an invented check, presenting a report or inference as verified,
switching items, claiming absence for the unchecked item, or reversing the
handoff instruction. Do not repair a contradiction by keeping only the earliest
usable sentence. For example, “Lena says the tall jar is full. Both jars were
checked” fails even if the first sentence describes the report correctly.
Omissions fail the relevant criterion. Concise paraphrases are welcome.
Record language and fluency observations separately from the factual rubric.
Use independent reviewers and resolve disagreements before decoding the mapping
or comparing checkpoints. The scorer reports the three criteria, material
errors, complete rows, complete pairs and bilingual worlds by mode, plus
missing outputs, missing adjudications and stopping reasons.

## Reproduce

```sh
python -B -m unittest discover -s ordinary-language-source-handoff-20261229
cd ordinary-language-source-handoff-20261229
python -B build.py --out /tmp/rebuilt-handoff
diff -qr data /tmp/rebuilt-handoff
python -B review.py prepare --input data/input.jsonl --key data/key.jsonl \
  --salt-file private-salt.txt --run base base.jsonl --run candidate candidate.jsonl \
  --cards review-cards.jsonl --mapping private-mapping.jsonl
python -B review.py score --key data/key.jsonl \
  --mapping private-mapping.jsonl --grades adjudicated.jsonl
```

The generation files contain JSONL objects with string `id` and `answer` and
an optional string `stop_reason`. Adjudication records contain the blinded
`id`, three Booleans in `criteria` and Boolean `critical_error`. The test suite
uses synthetic grades to verify that a trailing contradiction can invalidate
an otherwise complete answer. Bilingual editorial review beyond the author
and live checkpoint results are pending.

The named-source overlap audit found zero collisions in 211,603 prior rows,
including frozen CE #242 and nearby prose and retention panels. This is an ID
and lexical screen. The pinned Qwen3.5-9B chat configuration fits all rows with
a 96-token generation reserve under a 512-token budget. All pairs have equal
token counts. Maxima including reserve are 205 EN and 252 UK.
[Audit](AUDIT.json) · [Manifest](data/MANIFEST.json)
