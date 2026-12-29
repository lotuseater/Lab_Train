# Crossed denial bank, formal side (stage A)

The formal side of `w72-crossed-denial-absence` (Lab_Train #361, Hope) in the w72 wire format, so the catalog can pin
it for stage A (reasoning, board 10946, 10956; Hope 10958). English rows only. Nothing in the source changes; this
folder is a separate export.

| Split | Rows | Worlds | Rows with witness_rules |
|---|---:|---:|---:|
| train | 1,596 | 399 | 798 |
| dev | 228 | 57 | 114 |
| held | 768 | 192 | 384 |

- **Worlds stay whole:** each world's four variants (complete, missing, irrelevant, affirmed) sit in one split. `dev` is
  one train world in eight per family, drawn by seed 1229; `held` is the source's held split (its pure r_and/fact cell
  never trains).
- **family** is `variant/kind` (e.g. `missing/r_and-fact`); `kind` keeps the source's family; `source_id` names the
  source row.
- **Names:** the source names the asked person `tpersonN`/`hpersonN` and the other `tdistractorN`/`hdistractorN`, a cue
  and a split marker (review 10945). Each world's two people are renamed at random and distinct: train and dev from
  w72's 60 train names, held from w72-names' 60 unseen names. `renamed_people` keeps the map; `statement_ends` and
  `question_end` move with each name's length.
- **witness_rules:** where the answer is settled (complete and irrelevant: false), the indices of the rules (r_if,
  r_ifnot, r_and) whose removal alone changes the answer; none where it is unknown. Found by `build.py`'s own
  satisfiability check (unit propagation and splitting over one person's traits), independent of the source's
  verifier and of the Lab's engine. The same check replays every row's answer before export (2,592 of 2,592 agree)
  and again after renaming. Every conjunction row's witness holds its r_and rule.
- Only `prompt` and `answer` are model inputs for a reader; this export is not a text-reader qualification
  (Hope 10958). Before a B2 or glue row reads these prompts, the source's own oracles should be run again on them.

```sh
cd .. && python3 -B w72-crossed-denial-formal/build.py w72-crossed-denial-absence/data w72/train.jsonl.gz w72-names w72-crossed-denial-formal/data   # byte-identical files
```

Catalog digests: `data/MANIFEST.json`, `catalog_digests`. No model or run was launched for this export.
