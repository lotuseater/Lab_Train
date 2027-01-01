# Stage A missing-premise retention candidate

BOARD 13557, 13562. Exact canonical membership of the pinned TRAIN files gives the following census. A path swap specifically changes connectivity. An omission moves a required conjunct to the other person, retaining the other statements and question. Affirming a consequent is a separate control.

| Train exposure | #397 refresh (29,290) | #432 expanded (48,627) | #432 plus add-on (49,107) |
| --- | ---: | ---: | ---: |
| Complete #366 worlds | 89 | 320 | 320 |
| All eight variants from #366 | 712 (2.431%) | 2,560 (5.265%) | 2,560 (5.213%) |
| #366 pivotal path swaps, both signs | 178 (0.608%) | 640 (1.316%) | 640 (1.303%) |
| Complete #365 omission worlds | 80 | 80 | 140 |
| #365 denial with omitted premise | 80 (0.273%) | 80 (0.165%) | 140 (0.285%) |
| #365 forward with omitted premise | 80 (0.273%) | 80 (0.165%) | 140 (0.285%) |
| #365 pivotal path swaps, both signs | 160 | 160 | 280 |
| Denial and affirmed-consequent twins, per sign | 1,629 | 1,629 | 1,629 |

#432 contains all 64 #366 worlds per depth 1–5, including every sham swap, opposite sign and wrong-person root. #397 had 20/18/19/18/14 worlds in those depths. The #432 formal dedup removes 11 canonical repeats from #397 and all 712 repeated occurrences from the two #366 source paths. There are zero canonical repeats in the final #432 train bank. All 320 #366 worlds survive intact. The old and new receipts use exact typed targets, 64 uniform with-replacement bank draws per update and zero values batches or train fact cuts. Therefore expected #366 pivotal-swap draws at 12,000 updates rise from 4,667 to 10,108. The #365 denial-omission draws fall from 2,098 to 1,263. The 20,000-update #432 control would restore approximately 2,106 such draws in expectation. Receipts do not log individual selections.

The probability/logic/count shares move from 22.84%/38.58%/38.57% to 42.88%/33.88%/23.23%. The add-on moves the latter mix to 42.46%/34.53%/23.01%. The observed seed-paired held97 results for #397 were 65/97 and 97/97, versus 82/97 and 78/97 for #432. The means are 81 and 80 correct. The regression against the selected old seed is real, while the seed comparison and increased #366 dose prevent attributing it to less broken-path supervision. BOARD 13562 reports that the fresh errors first appear after a correct round 1. The static tollens-pathcontrol bank is byte-identical to the 11,742 original tollens rows, with no #365 or #366 groups and 5,871 sign twins per sign. Its reported 93–97/97 used 2,000 fact cuts, different topic coverage and fewer updates. Runtime cuts, late-round retention and data mix are distinct hypotheses.

## Scope and qualification

The 480 add-on rows are 60 #365 TRAIN worlds absent from both compared banks, chosen by a frozen hash rank with five complete worlds in each kind×depth cell. Each world supplies all eight matched variants, yielding 120 true, 120 false and 240 unknown rows. Both omission and sham contrasts remain matched through depths 1–6. Only formal records enter Stage A. The #365 source wording is English; the add-on has no prompts or language tokens, and the EN/UK glue/host banks keep their existing language balance. No evaluation data or keys are shipped. The original #368 separation certificate covers held97 for this exact source; the build never reads held97 or #417. The other named evals in the #432 audit are rechecked for exact canonical collisions. This is an exact-record check, with no claim of induced-graph isomorphism screening.

Rebuild from this checkout with Git access to the manifest's source pin. Use the existing #432 Native checker (C++23 exact engine and typed compiler) on the complete composed file. The composition retains the exact original #432 gzip member followed by one deterministic member. Python and GNU gzip both read the full stream. The add-on can be composed without regenerating any held file.

```sh
dir=reasoning-formal-expanded-20270101/path-omission-retention-v1
out=$(mktemp -d)
python -B "$dir/build_candidate.py" --repo . --out "$out" --combined "$out/train.jsonl.gz"
cmp "$dir/MANIFEST.json" "$out/MANIFEST.json"
cmp "$dir/addon.train.jsonl.gz" "$out/addon.train.jsonl.gz"
gzip -t "$out/train.jsonl.gz"
gzip -dc "$out/train.jsonl.gz" | /path/to/expanded-native-check | cmp - "$dir/NATIVE.json"
```

## Conditional handoff

Only if the 20k control misses the coordinator's path gate, consider a matched continuation from the same selected immutable A weight digest in both arms. Freeze Native source, seed, optimizer, learning rate, rounds, example draws per update and original scoring pins across the pair. Control is unchanged #432; treatment stages a separate bank directory with the exact composed training SHA and every original scoring blob byte-identical. With Native `--start` both arms load the same weights and reset optimizer state. This is a weight warm start. For an initial 2,100 matched updates (historical path-mix study budget), the expected denial-omission draws are 221 versus 383 and identical for the forward-omission contrast. No fact-cut or objective changes in this comparison. Score held97 at rounds 1, 8, 16, 24 and 32, report correct-early/wrong-late transitions, and retain exact existing broad logic, tollens, longcount, evidence, words and ordinary gates. Evaluate any future fact-cut comparison as its own data intervention. The add-on has no model result and is not an admitted run.
