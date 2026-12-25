# Ethics formaliser bank, Sol's wordings · 25 December 2026

The same ethics situations as `reasoning-ethics-text-20261225` (records, engine verdicts, sentence-to-edge alignment,
the same kinds and held kinds), written in the sentences of a named writer who is not Claude: Sol's eth_* wordings
(`writer: model:gpt-6.2-sol`, Lab `results/values-27b-1225/wordings.json`, PR 2208), in Ukrainian and English. It
replaces the older bank for training: that bank's templates were written in Claude sessions and are barred by the
Lab's data rule. Every row names its author.

Built by the Lab's `build_ethics_text_bank --wordings` (command, commit and source hashes in MANIFEST.json). Every row
is read back with the writer's inverse (`labnn/reasoning/ethics_wordings.h`) to a record the engine judges the same
before it is written.

Splits, per language (`data/uk`, `data/en`):
- `train`: training kinds, taught sentences (19,968 rows).
- `dev`: the same kinds, another seed, taught sentences (1,040).
- `held`: kinds never in training (combo_three, combo_four, no_permissible_act, consent_scoped), taught sentences (1,024).
- `words`: the training kinds with the writer's held sentences, never in training (1,040): reading new wording.

Shortcut audit (`experiment_ethics_text_shortcut --wordings`, `data/LANG/shortcut-audit.txt`), share right:

| reader | dev uk / en | held uk / en | words uk / en |
|---|---|---|---|
| majority | .481 / .481 | .375 / .375 | .481 / .481 |
| per-kind majority | .519 / .519 | .375 / .375 | .519 / .519 |
| words (naive Bayes) | .338 / .320 | .221 / .242 | .000 / .000 |
| exact parse | 1.000 | 1.000 | 1.000 |

Words alone stay below the majority: the verdict needs the edges, not the scene's vocabulary. On `words` naive Bayes
sees only unseen phrasing (0). Twin pairs (two rows differing by one edge): words get both right .02 to .10.
