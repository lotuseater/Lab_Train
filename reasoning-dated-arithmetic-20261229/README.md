# Dated arithmetic with stale and current edits

This original Ukrainian and English bank answers BOARD 9857 and 9866.
It uses ordinary problems about prices, deliveries, schedules, budgets
and distances. Each log gives five to ten dated notices. Half the worlds
use zero revisions and contain an inactive draft. The other half revise,
withdraw or expire one to three quantities. The initial draft or
superseded notice remains visible. Independent confirmation and
same-source reprints occur equally often, as do ascending and descending
publication order. The starting rate and extra amount are equal in half
the worlds. The amount of one field does not determine another.

| Split | Worlds | Rows | Use |
| --- | ---: | ---: | --- |
| Candidate train | 480 | 11,520 | Prompt, response, statements, supersession links and worked steps |
| Held | 240 | 5,760 | Separate prompts and scorer-side key |

Splits use distinct scenarios, wording frames and numeric histories.
Within a world, cross two observation dates with two effective dates,
two languages and three value arms. The four cutoff queries for each
arm use the same immutable log. The stale arm changes one value in a
superseded notice or inactive draft and preserves the answer and its
support. The current arm changes one active quantity and changes the
answer. The 1,920 held twin sets pass both checks. The design also
includes prospective changes, observed retroactive changes, withdrawals
and expiry without resurrection.

The reply includes two to four integer operations, the controlling
record IDs and the total. Reprints never create a second support ID.
An independent confirmation supports its target while the target is
active. A cancellation or expired controlling notice explains a zero
adjustment. In the machine-readable worked traces, `copied` records
carry source IDs, `operator` marks each operation, and `derived`
records carry operands and the result. An inactive zero adjustment is
marked derived by the reporting rule.

Explicit supersession replay and independent SQL over the rendered
notices agree on all 17,280 rows, including their source IDs. The held
scorer reports answers, every arithmetic line, exact support,
whole responses, complete cutoff quartets, complete value twins and
complete bilingual worlds.

| Held shortcut | Correct answer and support |
| --- | ---: |
| Ignore the observation cutoff | 4,500/5,760 |
| Ignore effective dates and expiry | 5,100/5,760 |
| Count same-source reprints as independent support | 3,510/5,760 |

Use the full context. The qualification measures the pinned 9B chat
template at 512, 768 and 1,024 tokens, with 128 answer tokens reserved
on held. Use 1,024 for uniform full-context comparisons. Named overlap
checks found zero collisions across 204,003 rows from frozen CE #242
and named neighboring fixtures. Train and held also had zero lexical
collisions. Maximum full contexts were 778 train and 814 held. Keep the held
prompt and key outside training, and send only the prompt to the model.
The candidate training file is opt-in. This is a synthetic bank with
one version chain per field and a prescribed calculation order.
Model performance is unmeasured. [Manifest](data/MANIFEST.json) ·
[Qualification](QUALIFICATION.json)

```sh
folder=reasoning-dated-arithmetic-20261229
python -B -m unittest discover -s "$folder"
python -B "$folder/panel.py" build --out /tmp/dated-arithmetic-rebuilt
python -B "$folder/panel.py" score --key "$folder/data/held-key.jsonl.gz" \
  --predictions predictions.jsonl
```

Predictions provide `id` and one full raw `answer`. Use
`audit.py --help` to reproduce the lexical and context checks.

[Held restoration extension](restoration/README.md) adds 48 independent
worlds crossing restoration, distractor load and query position.

[Matched retry candidates](retry/README.md) provide five opt-in training
arms for stale-value and out-of-order recovery at equal token budgets.

[Before/after cutoff pairs and matched as-of readout](CUTOFF-PAIRS.md)
