# w72 chances from observations

This separate English bank answers BOARD 9910 and 9919. It derives
probability questions from the original w72 transition chains of
depth one through three. The original w72 files remain pinned.
The observation sentences are the existing `ch_seen` forms by
`deepseek-v4.1-flash`, from the
[retired wording inventory](https://github.com/lotuseater/probabilistic-learning-lab/blob/1fdf7ec0924ae9beb8c0384292d9ad647fbc7bf8/tools/lab-jobs/kinds/glue-net/code/wordings.json).
Train uses its 24 taught observation forms and held uses its six held
forms. The question stems are authored separately for the two splits.

| Family | Train | Held | Question |
| --- | ---: | ---: | --- |
| Backward, evidential | 9,972 | 264 | Observe the final state and ask about the starting state. |
| Forward, causal direction | 1,800 | 180 | Observe the starting state and ask about the final state. |
| Independent roots, evidential | 2,400 | 240 | Observe both effects from disjoint chains and ask about one of their two starts. |

Each family is balanced over the three link depths. Both observed states
are kept together under the same wording form. The two-root groups cross
both observed states and both asked roots, with eight rows apiece. The
other branch's observation is an irrelevance control.

The pinned engine permits two observations on distinct parts. Its
formal checker permits one parent per effect and refuses a shared
effect with two causes. As a result neither of the evidential families
tests true explaining away. The causal-direction control conditions on
a starting state in the bank's generative model. It makes no claim
about estimating an intervention from observational data.

The exact transition calculation uses fractions. It drops an observation
pair when either state's posterior is undefined or closer than .005
to any half-step rounding edge. The probability is rounded to the
nearest ten percentage points. The exact C++23 engine agreed with all
14,856 retained answers, confirmed the rendered fields, and refused a
synthetic two-parent explaining-away record. All full chats fit 512 at
the pinned 9B tokenizer, with maxima of 371 in train and 408 in held
including the held reserve of 64. This check qualifies the formal engine
and input lengths. It does not register a glue slot or launch a run.

The two splits reuse distinct w72 source worlds and filter exact graph
signatures across splits. Group observations by `group_id`; keep
`source_worlds` together across families for any joint uncertainty
analysis. Provide only the held prompt to the model. Score the whole
response and show both held rows by depth and groups with every
observation arm correct. Repeating the unconditional probability
gives 81/264 backward answers on held (2/88, 27/88, 52/88 by depth),
42/180 forward answers and 70/240 independent-root answers. Also
report separately the rows where the rounded answer moves.
[Manifest](data/MANIFEST.json) · [Context qualification](QUALIFICATION.json)

```sh
dir=reasoning-formal-curve-20261225/w72-chance-evidence
python -B -m unittest discover -s "$dir"
python -B "$dir/build.py" build --out /tmp/w72-chance-evidence-rebuilt
python -B "$dir/build.py" score --key "$dir/data/held-key.jsonl.gz" \
  --predictions predictions.jsonl
```

For the native check, compile `native_check.cpp` with C++23 and
`tools/lab-nn/src/reasoning/formal_engine.cpp`, using the include path
`tools/lab-nn/include` from the revision in the qualification. Pipe
the output of `qualify.py --tokenizer ... --template ...` into the
resulting checker. No model or GPU execution.

## Catalog layout

`data/` contains `train.jsonl.gz`, `dev.jsonl.gz` and
`held_evidence.jsonl.gz`. The held file is a byte copy of the original
answer key. The dev file has 1,596 train-format rows from 588 newly
drawn source worlds. It contains 1,176 backward, 180 causal and 240
independent-root rows, with equal counts at depths 1–3 within each
family. Chain signatures from w72 train and held are excluded before
making complete dev groups.

Use `python -B build.py catalog --out /tmp/w72-evidence-catalog` to
reproduce the catalog layout. The shared pinned input is
`../catalog-dev-source.jsonl.gz`. Its generator takes the Lab
`tools/lab-jobs/kinds/glue-net/code` directory at
`8407f0997ff0b9c029e73f95423d93cc3bd92cae` via `--code`.
`qualify.py --dev` emits the native dev fixtures and checks chat length.
[Catalog SHA-256 pins](data/CATALOG.json) ·
[Dev qualification](data/CATALOG-QUALIFICATION.json)

## Fixed-answer probability readout

BOARD 10365 and 10375 call for a text-route measurement alongside the
existing typed specialist readout. `fixed_answers.py` takes already
computed, whole-string teacher-forced log probabilities. It uses the
unchanged #332 held key and exposes the input SHA and eleven canonical
candidate strings through its `candidates` command. Feed only the
held input and the candidate strings to inference.

Each input line contains the held `id` and a `log_scores` object
whose keys are exactly the eleven strings, from `0 percent` to
`100 percent`. Values are the sum of conditional log probabilities
across the whole answer. Use null only for true zero mass.
Score all strings from the same prompt and answer boundary. Choose
one fixed end-of-answer policy and pass it as `--completion-boundary`.
Use `eos` if the EOS token is included in every score and `none` if
the score ends at the last answer token. A baseline file must use
the same policy and tokenization convention. Supply sums without
length normalization.

The report gives the mean absolute error between the normalized
expectation and the **unrounded** oracle probability, in percentage
points. It gives the rounded gold answer's own error as a reference,
and separately reports rounded argmax accuracy and the share of wrong
argmax decisions one 10-point bin away. Ties are counted and resolved
toward the lower value. Missing rows are visible. Baseline differences
are restricted to matched IDs, with coverage reported. Metrics are
available overall, by family and by depth. `--include-rows` adds the
expectation, target and eleven normalized probabilities for each
scored row. Normalization is conditional on the fixed candidate list.

```sh
python -B fixed_answers.py candidates
python -B fixed_answers.py score --completion-boundary eos \
  --predictions text-route.jsonl --baseline parent-route.jsonl --include-rows
python -B -m unittest -v
```

These commands score supplied files without loading a model. The
raw free-answer panel and the specialist probability head remain
separate measurements.
