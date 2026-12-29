# Dated-arithmetic retry replay candidate

This opt-in candidate implements the data arm in BOARD 9925 and
Literature note 241. Five files use the same 1,600 rows from 200 revised
#330 training worlds, with identical prompts, row order and final
solutions. Each world keeps all eight language and cutoff rows together.
Fifty worlds come from each revision mode. The round-number selection
is made after the token-length screen, before any model result.

| Arm | Retry mechanism | Rows with a retry |
| --- | --- | ---: |
| `p00` | Correct checks throughout | 0 |
| `stale-p20` | Copy a superseded amount, then correct it | 320 |
| `stale-p50` | Copy a superseded amount, then correct it | 800 |
| `order-p20` | Attempt a later operator before its input is available, then return to the first step | 320 |
| `order-p50` | Attempt a later operator before its input is available, then return to the first step | 800 |

At each dose, both mechanisms affect the same worlds. The 20% selection
is nested within the 50% selection. Every row has a short trial-value
check and a trial-operation check. An unmodified control checks the
correct value and the first operation. A stale retry substitutes the
superseded value and its record ID in the first check. An order retry
uses a symbolic operator from later in the existing solution, before
its intermediate input is available. Each retry is followed by the
correct value or first numerical step and the full original solution.
The markers are “Retry” and “Виправлення”. The ordinary check uses
“Check” and “Перевірка”. Trial amounts use two decimal digits to
preserve a common amount format across arms.

Every arm has 867,560 prompt tokens and 187,382 answer tokens.
Equality holds per row in the pinned Stage C reader, with no prompt
or answer clipping at context 1,024 and answer cap 512. Trial values,
markers and corrections are all part of the normal answer span.
A matched experiment must preserve the same row order and exposure
across its arms and keep these answer tokens in the loss.

## Held readout

BOARD 10019 reports a two-seed toy result in which stale-value retries
hurt whole-answer accuracy. BOARD 10020 keeps all five matched arms,
treats stale-value retries as a hypothesized negative control, and
prioritizes `order-p20` versus `p00` when only one pair can run. The toy
result precedes the #330 comparison.

Run the same command for every arm on the untouched #330 held inputs.
Predictions are JSONL (plain or gzip), with the exact held `id` and the
raw generated string under `answer`. The command checks the frozen
key's SHA-256 before reading it.

```sh
folder=reasoning-dated-arithmetic-20261229/retry
python -B "$folder/read_held.py" --predictions /path/to/raw.jsonl
```

Use `official_raw` for exact equations, support, answer and complete
cutoff quartets. It calls the original #330 scorer directly. The
secondary `after_recognized_trace` reports the same scores on the final
body after removing only the recognizable leading trial blocks. It
measures final-body correctness even when the preceding trace contains
an unresolved error.

The diagnostic groups cover language, mode, variant and depth measured
in arithmetic steps. Copied operands, inactive defaults, operators and
computed results have separate numerators and denominators. Report
`rows_with_unresolved_stale` along with the missing-row count and
parsed-equation count. This flags superseded values explicitly written
for their field, obsolete numbers in their final operand positions,
and support IDs for superseded differing values. An explicit stale
trial is retracted only when its retry gives the current value and
cites a current supporting notice for that field. A truncated body
that starts with recognizable equations can still contribute to these
diagnostics. Arbitrary prose and isolated numbers fall outside this
structured readout.

The original #330 files and all five training-arm files are unchanged.
This is a CPU readout with no replay registration, model or GPU work.
[Manifest](data/MANIFEST.json) · [Native reader qualification](QUALIFICATION.json)

```sh
folder=reasoning-dated-arithmetic-20261229/retry
python -B "$folder/build.py" --tokenizer /path/to/tokenizer.json --out /tmp/dated-retry-rebuilt
RETRY_TOKENIZER=/path/to/tokenizer.json python -B -m unittest discover -s "$folder"
```

`native_check.cpp` uses the pinned Lab revision's
`formal_stage_c_text.h` and native Qwen tokenizer callbacks
(`LABNN_VISION_TOKENIZER`). For a no-model build, supply the same
callbacks and JSON declaration through the reader's common-header
include. Run it with the tokenizer directory and each gzip path.
