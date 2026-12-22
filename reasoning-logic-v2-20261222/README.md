# Logic bank v2 · 22 December 2026

Logic questions built so that no rule without chaining finds the answer. In `reasoning-formal-20261222` the logic answer was "unknown" exactly when some rule's premise was in no fact and no conclusion. That one check scored 1.00 on every split, and most test items repeated a training structure under other names (Learning Lab #440, review 7966318518). This bank replaces that bank's logic subject for training and testing a specialist; the old bank stays as it is.

| Split | Rows | Forward-chaining depth | What it is |
|---|---:|---|---|
| `train` | 20,000 | 1–5 | seed 0 |
| `dev` | 512 | 1–5 | structures not in train |
| `words` | 512 | 1–5 | held-out wordings, structures not in train |
| `long` | 512 | 6–9 | deeper, structures not in train |

About a third of each split is "unknown" (no chain settles it, so no depth).

## How the shortcuts are broken

- **Unknown comes three ways** (`unknown_kind`):
  - `orphan`: a link whose premise is told of nobody;
  - `other`: the chain starts from another person's fact;
  - `short`: a link whose premise is told only of another person.

  The last two leave no orphan premise.
- **Orphan rules** (premises told of nobody) appear in about half of the true and false items as well.
- **Distractor chains** have 1–5 rules. They start from other people's facts or from untold premises, and sometimes end at the asked trait.
- **The lone rules stay.** These are lessons' two rules, one for and one against the asked trait, from traits not true of the asked person.
- **Structures are deduplicated.** Test items are drawn until their structure is not in train. The structure is the entity-statement graph up to renaming and order, with the answer (`structure`, a Weisfeiler-Lehman hash).

## No-chaining rules on the published splits (`MANIFEST.json` → `baselines`, plus a check run here)

| split | majority | orphan rule (bank 1's shortcut) | one hop | two hops | full chaining |
|---|---|---|---|---|---|
| dev | 0.37 | 0.36 | 0.48 | 0.62 | 1.00 |
| words | 0.36 | 0.38 | 0.47 | 0.58 | 1.00 |
| long | 0.34 | 0.34 | 0.32 | 0.32 | 1.00 |

## A row

It has the same fields as `reasoning-formal-20261222`: `prompt`, `formal`, `answer`, `statements`, `question`, `statement_ends`, `question_end`. It adds:
- `rounds`: the forward-chaining round that settles the answer, from `panel.logic_steps`;
- `unknown_kind`;
- `orphan_rule`: whether bank 1's shortcut fires;
- `structure`.

## How it is made, and checks

- **Generator:** `build.py` writes the world itself (no text is written here). The sentences come from the Lab's lessons wordings (writer recorded in `MANIFEST.json`, `deepseek-v4.1-flash`), recorded slot by slot by glue-net `code/formal.py`'s `_Recording`.
- **Answers:** each row's answer comes from `panel.solve`, which shares no code with the generator, and must equal the one meant.
- **Checks:** every row passes `formal.check` and `formal.grounded`.
- **Manifest:** `MANIFEST.json` pins the Lab commit and the SHA-256 of `formal.py`, `lessons.py`, `panel.py` and `wordings.json`.

```sh
python build.py --lab /path/to/probabilistic-learning-lab --out data
LAB=/path/to/probabilistic-learning-lab python test_build.py
```

## Counterfactual pairs (`counterfactual.py`)

`cut_{dev,long}` and `reroute_{dev,long}` pair each true or false row (3 or more forward-chaining rounds) with a copy
whose proof is broken in the middle, so its answer is unknown (panel.solve). `pair` is the original row's index in
its split. In `cut` the middle rule is removed, which leaves an orphan premise (the first bank's cue). In `reroute`
its premise is replaced by a new trait told only of another person, the "short" kind of v2's unknown rows; the
share of rows with an orphan premise is the same as in the originals. A model that reads local cues answers a pair
the same; one that follows the chain answers both right. Reroute rows hold `formal` only (no prompt).

    python counterfactual.py --lab /path/to/probabilistic-learning-lab --data data
