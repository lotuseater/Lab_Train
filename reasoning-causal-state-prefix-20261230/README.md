# Bilingual causal state prefixes for places, lamps, and order

Companion to the count pack in Lab_Train #372. Completes the three remaining text domains in BOARD 10860. Every sentence has a gold state for all three entities. Two read-only questions share one exact writer context per language and variant.

| Split | Base worlds | EN/UK contexts | Queries | Verified prefix states |
| --- | ---: | ---: | ---: | ---: |
| Train | 480 | 1,920 | 3,840 | 28,568 |
| Held | 192 | 768 | 1,536 | 11,476 |

The 12 cells cross domain, length (7–12 or 16–24 sentences), and effect (persistent or erased by explicit reset). They contain 40 train or 16 held worlds each. Each world includes an identity/no-op sentence. The twin edits one middle statement about which pair exchanges rooms, toggles lamps, or exchanges positions. In persistent worlds the edit changes every later state. In reset worlds the two states are identical beginning at the reset sentence. The questions ask for two people's rooms, lit lamps and the status of one specified lamp, or the first and last names in a queue or list. The domains use exact synthetic transition rules with one train and one held wording family each. Entity labels also differ by split.

## Writer, reader and key

- `*-writer-input.jsonl.gz` contains `context` and exclusive UTF-8 byte `sentence_ends`. Feed only the context prefix through the selected boundary to a causal writer. IDs, language and domain are join metadata.
- `*-queries.jsonl.gz` contains the two questions for a separate read from that writer state. Join by row `id`. The question files and scoring keys stay outside the writer call.
- `*-key.jsonl.gz` contains all entity labels and states, an entity-ordered string in `running` per sentence, typed events, final answers by query ID, and one-based edit and optional reset positions. Lamp list answers are sets of labels; token order is immaterial. The pack treats test sets as distinct base worlds, not independent translations or variants.

Score exact all-entity state per sentence and report no-op accuracy, pre-edit invariance, post-edit effect, recovery after explicit reset, and both-correct final readout separately. Report English and Ukrainian separately at base-world level. The exact state and pairing checks validate the data. A model run is required to check that a learned writer's state is invariant under a query switch. The pretokenized RiM loader still needs a causal tokenizer adapter.

## Rebuild and checks

Original synthetic civilian data, CC0-1.0. Run `python build.py` and `python -B verify.py` in this directory. The verifier decodes both text versions, independently composes prefix permutations or switch parity since the last reset, checks offsets and gold, verifies all edit/recovery invariants, compares canonical shapes across splits under entity renaming with no-ops removed, and rebuilds all data and the manifest byte for byte. `VERIFICATION.json` records the counts.

## Score RiM output

For the merged RiM adapter, pass the `experiment_rim_host --out` prefix to the scorer. It reads the emitted `.prefix.tsv` and `.rows.tsv` and checks the IDs, languages, sentence numbers and byte endpoints against both packs' pinned held files.

```sh
python -B reasoning-causal-state-prefix-20261230/score_rim.py OUTPUT_PREFIX --arm loop --arm answer
```

The default metric is RiM's gold-length greedy `free_exact`; `--teacher-forced` selects `result_exact`. A strict world requires both twins to be correct at every sentence for one language. A complete matched prefix requires both twins at that sentence. The report separates before edit, changed state, after reset and final, and gives no-op results separately. It stratifies by language, task, length, reset condition, and initial-stock band for counts. An incomplete world from a capped run does not enter the strict denominator. Use the expected and observed counts to check coverage. These are state-correctness measures. Hidden-state invariance and free responses with a learned stopping point require separate traces.

For Native #5732 matched-twin swaps:

```sh
python -B reasoning-causal-state-prefix-20261230/score_rim_twins.py OUTPUT_PREFIX --arm loop
```

This scorer also takes `.foil.tsv`. It verifies the donor is the reciprocal edit/base row at the same world, language, domain and sentence; checks the intervention class against the held gold and edit/reset indices; and rejects missing or duplicate auxiliary scores. Reported counts include directed donor following, reciprocal both-directions following, recipient damage, and sham and identical-prefix checks. The clean-pair denominator requires both original unswapped rows to be correct. Unpaired caps are reported separately. These are matched **prefix** intervention counts, with both language and size strata independent. Use the normal trajectory scorer above for strict correctness across every prefix of a world.

### RiM question-readout base/edit pairs

Use this with the existing `--prefix-pack` held runs from #5724. Supply the original pack and the same `--tests` cap used by the run.

```sh
python -B reasoning-causal-state-prefix-20261230/score_rim_questions.py RESULT.json --pack state --tests 32 --steps-long
python -B reasoning-causal-state-prefix-20261230/score_rim_questions.py rim.rows.tsv --pack counts --tests 32
```

The scorer verifies the pack checksums and reproduces native row numbering from writer order, query order and the per-split cap. It requires complete arm coverage with matching row numbers and split names. Use the original output and checkout, since legacy score TSVs carry no question IDs to validate rows reordered inside a split. Keep the two packs separate.

Pairs share the same base world, language, exact question text and question position. Each arm is correct on a pair only if both the base and edit have native `result_exact=1`. Reports separate changed and equal gold answers, language, and domain and condition. They include loop minus direct and a percentile bootstrap interval that resamples base worlds, retaining all questions, variants and languages of each sampled world. The interval is omitted for a single world. With the registered cap of 32, state has 192 pairs from 48 worlds (90 changed, 102 equal) and counts has 32 changed pairs from 8 worlds. An odd cap can leave unpaired rows, which are counted explicitly.

This is the supplemental paired read from BOARD 11407. BOARD 11333 still governs the original row-level promotion decision. The legacy native flags give no answer terminator or generated-token evidence. Use the separate matched-prefix scorer for `--prefix-state` intervention outputs.
