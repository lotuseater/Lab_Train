# Stage B2 views of the held identity twins

This English-only export answers BOARD 9529 using the 513 existing
held worlds from Lab_Train #315. Each world retains its four arms.
The roster is folded into each named person's first statement. Byte offsets
delimit one foreground record per statement and a separate question.
The qualified role mention ends with its shift qualifier, so B2's last-word
candidate rule distinguishes the shift even when both people share the role.

| File | Rows | Use |
| --- | ---: | --- |
| `held-input.jsonl.gz` | 2,052 | Prompt-only evaluation |
| `b2-held-resolved.jsonl.gz` | 1,539 | Stage B2 rows for the three resolved arms, with projection types |
| `b2-held-unresolved.jsonl.gz` | 513 | Stage B2 layout and pointer diagnostics for the unresolved arm |
| `held-key.jsonl.gz` | 2,052 | Canonical binding and complete answers, with source IDs and exact byte spans |

Only same-name and qualified-role rows carry a B2 alias triple. Distinct
and unresolved rows carry an empty alias array. Their B2 `formal` fields
use the visible probe subject as a pointer target. The canonical distinct
completion and both unresolved completions live in the held key.
Use the held key for canonical engine ceilings and four-arm scoring.
The B2 surface projection is a layout diagnostic in the distinct and
unresolved arms. The native exact engine expects a single grounded
person and has no operation for ranging over two candidate referents.
In particular, a distinct count probe projected onto the unbound
nickname can fail with a missing stock. The unresolved answer is
`unknown` because the two canonical completions disagree.

Use this as a separate held input. A Stage B2 experiment that selects
banks by registered name still needs the appropriate run-side pin and
split registration. Keep prompt-only export separate from the key and
all views out of training. This is a compatibility export of held English
material. It supplies no new bilingual measurement.

Using exact Lab revision `55717ee9a1794945cbf8c53925a40ec8ba5d46e6`,
the C++23 layout, token layout, target and entity decoders accepted
2,052/2,052 B2 rows. The native exact engine agreed on 1,026/1,026 directly
resolved aliases and 2,565/2,565 canonical completions. With the pinned
9B wrapper, all 513 name pairs remain equal-length, 343 quartets remain
equal-length and all rows fit 512 tokens with 64 reserved. Maximum context
including reserve is 357. For all-arm length-controlled comparisons use
the original #315 prompts or stratify by measured length. No model run.
[Manifest](data/MANIFEST.json)

```sh
python -B -m unittest discover -s reasoning-formal-curve-20261225/w72-identity-twins/b2
```

For the native check, compile `check.cpp` with the pinned Lab
`tools/lab-nn/src/reasoning/formal_engine.cpp` and the
`tools/lab-nn/include` include path using C++23. Pipe the output of
`audit.py --tokenizer ... --template ...` into the resulting checker.
