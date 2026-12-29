# Paired readings before and after a cutoff

This CPU readout implements the paired analysis in BOARD 10151 on the
frozen #330 and #331 inputs and keys. It uses the existing exact response
parser. A numeric pair succeeds when both final answers are correct;
a full pair additionally requires every equation and the exact
supporting IDs on each side.

Observation-date pairs keep the effective date fixed. Effective-date
pairs keep the observation date fixed. World, language, value edit,
distractor load and query position are fixed within each pair.
Read changed-answer pairs separately from pairs where only work or
support changes and from unchanged controls. The report also counts
earlier replies that incorrectly give the later answer or the entire
later response. Each row belongs to two pairs, so pairs are not
independent samples. Resample by world.

| Panel | Cutoff changed | Pairs | Changed answers | Both full if the later gold response is copied |
| --- | --- | ---: | ---: | ---: |
| #330 | Observation | 2,880 | 1,250 | 1,620 |
| #330 | Effective | 2,880 | 600 | 2,280 |
| #331 | Observation | 3,456 | 3,456 | 0 |
| #331 | Effective | 3,456 | 864 | 2,592 |

Copying the later response is an analytic control. It gets zero
both-right on every changed-answer stratum. On #330, ten observation
pairs have equal final numbers but different work or support. The
control gets all ten final-number pairs and zero full pairs.

Export raw `id` and `answer` rows for each arm on the same panel. Use
the actual as-of arm name in `--asof`, with history eligibility checked
by the run's receipt. The tool scores each arm across all frozen pairs.
Comparisons only count pairs with all four replies submitted. A
submitted malformed reply is scored as wrong. Unmatched pairs are
reported explicitly.

```sh
python -B temporal_pairs.py --panel 330 --asof history-asof \
  --arm history-asof=asof-replies.jsonl --arm history-full=full-replies.jsonl \
  --replay-order 'history-asof=order from the experiment receipt' \
  --replay-order 'history-full=order from the experiment receipt'
```

Record actual replay order from each training receipt. #340 files have
identical stored row order across arms; runtime order is an experiment
property. If the order is unavailable, omit the corresponding option
and the report records null. This readout does not perform projection,
train, or run inference.
