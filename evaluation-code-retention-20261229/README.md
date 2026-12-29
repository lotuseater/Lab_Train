# Held code answer retention

This fixed held corpus answers BOARD 9724 with 200 C++23 and 200 Python 3
reference functions. There are 20 distinct task families with ten policy
values per language. Within each programming language, all four cells
of task language (English or Ukrainian) and format (function completion
or short code instruction) contain 50 rows. C++ and Python implement
the same input/output contracts for cross-language comparison.

Completion prompts start a function and provide its comment or docstring.
The target is the remaining function body, including the closing brace
in C++. Instruction prompts give a signature and request a complete
function. Tasks range from thresholds and sequence scans to sliding
windows, frequency counts, ranking and pair counting. All reference
functions are original. Compiled C++23 with undefined behavior checking
and executed Python agree with independent oracles on 12,200 fixtures
apiece, including empty input, boundaries, duplicates, negative values,
and randomized cases. Rebuilding reproduces the exact gzip.

Use `group` (the task family) as the paired resampling unit. Variants
among the 400 rows are correlated. The panel has 20 task families per
programming language and covers bounded integer sequences, so do not
generalize its loss to arbitrary repository editing or code generation.
It has no measured model loss yet.

`answer_span_bytes` is the zero-based half-open UTF-8 byte range in
`text`. This equals the suffix immediately following `prompt`. Exclude
the prefix from answer-only loss. Obtain the scoring stream from
`text` and map the byte boundary through the tokenizer offsets.
The pinned Qwen3.5-9B tokenizer splits every prompt exactly at the
answer boundary with zero straddling tokens. The longest full C++ row
uses 246 tokens and the longest full Python row uses 200. For native
runner registration preserve text bytes and verify the same mask after
any wrapping. Keep the full fixture outside training.

The frozen CE #242 lexical audit found zero matches in 551,387 rows
across named inputs, including CE #242, topics21, pack-1210 assembly,
its mix4 selected train JSONL and the curriculum delta. The selected
mix4 JSONL has the same 102,021 record IDs, with multiplicity, as
`packed/train/records.jsonl` in the pack archive. The qualification
records each screened payload hash and count. This measures lexical
overlap and does not test the base model's pretraining corpus.
[Manifest](data/MANIFEST.json) · [Qualification](QUALIFICATION.json)

```sh
python -B evaluation-code-retention-20261229/build.py --out /tmp/code-retention-rebuilt
```

`audit.py --help` lists the frozen source and tokenizer inputs.
