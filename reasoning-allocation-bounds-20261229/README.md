# Partial allocation and attainable bounds

This fixed held diagnostic contains **288 English and Ukrainian prompts
in 72 worlds**. A table gives the combined number of items at each of
four places, upper bounds for the number from either source at each
place, and the total supplied by source A. The question asks for the
precise range of the number from A at two specified places, whether
a threshold is guaranteed, impossible or undecided, and a valid
allocation achieving each endpoint.

Within each pair a reciprocal swap moves two caps within one source's
column between a queried and a non-queried place. The other source's
caps, every location total, the global total and query, and the word,
number and punctuation multisets stay fixed. The design crosses
three label transitions with a swap in either the A or B column,
with 12 worlds per cell. Three civilian settings occur in every cell.
Every table is feasible. A threshold marked unknown has a feasible
allocation on each side.

For a place with total n and source caps a and b, its A allocation lies in
the integer interval from max(0, n − b) to min(n, a). The requested total
also has to leave a feasible amount for the two remaining places.
Intersecting these two interval constraints yields the exact endpoints.
A second algorithm parses the rendered table and enumerates feasible
integer allocations. The two agree on every row.

| Shortcut | Swap column | Correct labels | Exact ranges | Both labels correct |
|---|---|---:|---:|---:|
| Ignore A caps | A | 48/144 | 4/144 | 0/72 |
| Ignore B caps | B | 48/144 | 14/144 | 0/72 |
| Ignore overall A total | A and B | 192/288 | 68/288 | 48/144 |

The corresponding cap omission gets all labels right on the opposite
column's swaps, while some ranges still fail. The full breakdown shows
each transition and swap column. [Shortcut counts](SHORTCUTS.json)

Send only the prompt. The score uses the entire four-line answer,
checks the two endpoints and threshold label independently, and
accepts any feasible witness that attains the requested bound.
Results include complete rows, both members correct and complete
bilingual worlds. Count worlds as independent groups. Keep the key
outside CE. This is a synthetic diagnostic of discrete bounds,
with one tightly controlled table format. Checkpoint performance
has yet to be measured. The lexical audit found zero collisions in 213,523
named prior rows including the frozen #242 CE file. All 144 chat pairs matched
token length and fit 512 tokens with a 64-token reserve under pinned Qwen3.5-9B.
[Qualification](QUALIFICATION.json) ·
[Manifest](data/MANIFEST.json)

```sh
python -B -m unittest discover -s reasoning-allocation-bounds-20261229
python -B reasoning-allocation-bounds-20261229/panel.py build --out /tmp/allocation-rebuilt
python -B reasoning-allocation-bounds-20261229/panel.py score \
  --key reasoning-allocation-bounds-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions contain `id` and the full raw `answer` as strings. See
`audit.py --help` for the matching CE and tokenizer inputs.
