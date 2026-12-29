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

Use the frozen #330 held twins to score support, steps and complete
cutoff quartets on raw generated responses. A separate marker count
can measure how often the model writes a correction marker. The
original #330 train and held files stay byte-identical and no rows
were taken from held. This design tests retries against an
equal-length correct-check control. It does not establish model gains.
No replay registration, training or GPU work was started.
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
