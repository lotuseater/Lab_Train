# Equal-length stale text controls

This matched development fixture follows BOARD 7733 and uses 96 existing #268 query rows from 12 worlds. It selects the historical exclusion and late reinstatement questions whose relevant current and stale directives disagree. The full facts and cutoff stay fixed within each intervention group.

| Arm | Text shown |
| --- | --- |
| Retained | Both opposing notices at their baseline positions |
| Unrelated | Replace the stale notice with an otherwise identical notice for unrelated ID V99 and its new notice ID D99 |
| Swapped | Exchange the two equal-width token spans for the stale and current notices |

English retained text is the original #268 prompt. Ukrainian exclusion wording is normalized to «зняти зі списку» in all three arms so its width matches the positive phrase. This changes that baseline's phrasing relative to #268. All gold labels, totals and controlling notice IDs are unchanged. The generator verifies the exact original and modified token arrays: no token outside the stale span changes in the unrelated arm, and the swap equals the direct slot-for-slot exchange. An SQL reparse gives the same result on every arm. No attention or text removal is executed.

Provide only `prompt` to the model. Keep keys and positions offline. The positions sidecar identifies the exact rendered and input-ID hashes for the same compact JSON ID representation as #268. It records the current, stale and replacement ranges where present. The tokenizer and template pins match #268. This is a matched control in 12 reused worlds, suitable for diagnosis outside CE and final confirmation. The pinned wrapper plus 64 output tokens fits all rows under 512, with maxima of 330 EN and 465 UK.

Compare full answers and stale-notice citations by arm, separately for historical exclusion and late reinstatement. Report paired losses and gains, and complete worlds. A stale citation can occur with the correct amount, which the scorer keeps visible. Only synthetic outputs were used for regression tests.

```sh
python -B -m unittest -v
python -B text_controls.py build --tokenizer "$TOKENIZER" --chat-template "$CHAT_TEMPLATE" --out /tmp/scope-text-controls
diff -qr text-controls /tmp/scope-text-controls
python -B text_controls.py score --predictions predictions.jsonl
```

Prediction rows contain `id` and raw `answer`. See the [parent panel](README.md) and its tokenizer pin. Original data and derivative text are released under CC0-1.0.
