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
