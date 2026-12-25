# Ethics formaliser bank · 25 December 2026

> **Not training data (25 Dec).** The sentences of this bank come from the templates in the Lab's
> `labnn/reasoning/ethics_text.h`, which were written in Claude sessions; the owner's data rule (the Lab's
> `docs/PLANNED-TESTS.md`: no text written by Claude enters training data, because of Anthropic's terms on
> using outputs for training) bars them. The records, verdicts and
> alignments are sound. Redraw with a named writer's wordings (`build_ethics_text_bank --wordings FILE`, Lab
> `results/values-27b-1225/wordings-request.json`) before any training; use this bank for tests of structure only.


Ethics situations written as plain sentences, each with the formal record the sentences state and the engine's verdict. The record is the target for teaching a formaliser (the specialist's input glue) to read a situation into the ethics engine's representation (Learning Lab `tools/lab-nn/docs/ETHICS-E1.md`, `labnn/reasoning/ethics_record.h`). All text is rule-made by the lab's generator (`labnn/reasoning/ethics_text.h`): one sentence per edge of the record, two wordings per operator, sentences in random order; the templates were written in Claude sessions (see the note above).

| Split | Rows | What it is |
|---|---:|---|
| `train` | 19,968 | 26 training kinds (twins, combinations, E1b/E1e/E1g/E1i training kinds, mirror pairs), seed 0 |
| `dev` | 1,040 | The same kinds, another seed |
| `held` | 1,024 | Kinds never in training: `combo_three` (E1b), `combo_four` and `no_permissible_act` (E1f), `consent_scoped` (its `eth_consent_covers` edge never appears in train) |

## A row

```json
{"split": "train", "kind": "coercion", "cell": "coerced", "group": 0,
 "text": "Plan B is one of the options. Ada would carry out plan A. ...",
 "sentences": ["Plan B is one of the options.", "..."], "edge_of": [3, 0, ...],
 "record": {"nodes": {"case": 1, "person": 5, "act": 4, "right": 1, "consent": 1, "rule": 0, "claim": 0},
            "edges": [{"op": "eth_option", "args": [0, 0], "nums": []}, "..."]},
 "verdict": {"act": ["chosen", "worse", "forbidden", "worse"], "chosen": [0], "score": [...]}}
```

`edge_of[i]` is the index in `record.edges` of the edge that `sentences[i]` states. Plans are "plan A".."plan F" (act 0..5); people are named Ada, Borys, Chen, Dana, Emil, Farah, Gleb, Hana, Ivo, Jun (person 0..9); rights, consents, rules and claims are numbered from 1 in the text and from 0 in the record. Each twin group holds two rows one edge apart whose chosen sets differ (`group` pairs them).

## Checks

Every row was parsed back by the exact inverse of the templates (`parse_ethics_text`) and judged by the engine before it was written: the same verdict on all 22,032 rows. The verdict does not come from the words alone (the lab's `experiment_ethics_text_shortcut`, fitted on train): naive Bayes on word unigrams and bigrams gets .347 of dev and .166 of held, below always answering the commonest chosen set (.481 and .375), and gets both rows of a twin pair right in .115 of dev pairs and .004 of held pairs; the parse gets 1.000 of both. `MANIFEST.json` gives each file's SHA-256 (uncompressed), its rows by kind, the lab commit and the SHA-256 of the three sources.

## Rebuild

From the lab at `lab_commit`: build the CMake target `build_ethics_text_bank` (tools/lab-nn) and run the command in `MANIFEST.json`, then `gzip -n -9` each file.

## What this bank does not test

The wordings are fixed templates, so a formaliser trained here learns these sentences, not free text. Held wordings and paraphrase need another source; held kinds test structure only.
