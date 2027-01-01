# Photographic history with same-kind foreign instances

A train-only companion to [#504](https://github.com/lotuseater/Lab_Train/pull/504). The earlier bank teaches absence when a ring lands on background. Here both rings land on real objects of the same broad kind, and only the object from the final photograph can be the answer. For example, a marked horse from another photograph is absent even when two other horses are visible.

For each group, use two photographed instances and the same question for all four combinations of cue order and final photo. Either changing cue order or changing only the final photo flips the answer between `outlined` and `target_absent`. The distractors are shared within each quartet. The withheld control removes both rings and the sham control recolors only the ring the question did not select. The reciprocal donor control reverses the two marked frames. A final-only or cue-only rule has a 50% row ceiling and cannot pass a complete quartet. Comparing the selected cue's scene with the final scene can solve presence here. The control tests cross-scene identity and ordinal routing. Applying it does not establish same-scene instance matching, temporal tracking or memory beyond a measured attention window.

Each gap has 704 rows (352 EN, 352 UK), 176 quartets and a 50/50 presence split. There are 22 disjoint source-photo pairs and 44 target-bearing source photographs per gap. The 2,112 total rows include repeated view lengths, languages, ordinals and marker choices. All pixels and photographs come from #504. Manually reviewed pairings are frozen in [pairs.json](pairs.json). Broad bird categories cover mismatched fine-grained species labels. Five proposed pairings with ambiguous common classes were excluded. Every long view uses all 64 eligible #504 distractor photos, excluding its two cue photographs. Treat this as additional supervision for the same train bank, and keep its related rows grouped when mixing it with #504. It adds zero independent photographic sources. The fixed #501 held split retains its original role.

Use only the question and ordered opaque frame IDs from `inputs.jsonl.gz` for model input. Reuse the #504 frame materialization and [photographer attribution](../independent-photo-history-v2/ATTRIBUTION.md). Keep the key and intervention metadata separate. The supervising target is a JSON status plus a mask when applicable. Count both rows and answer tokens. At each gap, the deployed tokenizer counts 42,580 serialized target tokens before EOS, including 2,464 absence tokens (5.79%) across both languages. Use both presence performance and complete-quartet performance in any later readout.

## Rebuild and verify

From the Lab_Train root, use the `#504` frame materialization and the deployed `fe000e3e` tokenizer with the native encoder. The verifier reads the pinned upstream Git objects, calculates the marked centers from actual changed pixels, decodes the upstream masks and independently derives all presence labels from source identity. It checks the quartet margins, source clustering, exact suffixes, frame bytes and all controls.

```sh
dir=candidates/photo-history-instance-absence-v1
parent=candidates/independent-photo-history-v2
tmp=$(mktemp -d)
python -B "$dir/build.py" --parent "$parent" --out "$tmp/data"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/verify.py" --repo . --parent "$parent" --data "$tmp/data" \
  --frames FRAMES --tokenizer TOKENIZER_DIR --encoder NATIVE_ENCODER \
  | cmp - "$dir/QUALIFICATION.json"
```
