# G3 equal-depth control

This evaluation-only companion addresses BOARD 12547. Each of 96 new worlds contains two disjoint chains of equal depth, with one positive and one negative terminal implication in the same declarative form. Each language has 24 worlds at each depth from 2 through 5. The panel asks both people about both terminal traits, then repeats the four questions with only the two root owners exchanged. Rule order, terminal signs, question wording and trait names stay fixed within the group. Each eight-row group contains two `true`, two `false` and four `unknown` labels.

Use both `data/held_*-input.jsonl.gz` files for inference. Pass only `prompt` to the model and keep `id` in the evaluator. The two `data/held_en.jsonl.gz` and `data/held_uk.jsonl.gz` files contain the scorer-side Native keys, signed rule targets and UTF-8 offsets. The panel has 768 rows per language and 96 independent base worlds across the two languages. It has no training split.

`python -B score.py predictions.jsonl` expects one `{"id":"…","answer":"true"}` record per input, with exact labels apart from surrounding whitespace. Use `--language en` or `--language uk` for a one-language readout. Report complete-eight accuracy and row accuracy per language and depth. Complete-16 across the two languages is supplemental. Use the base world as the unit for paired uncertainty estimates. Keep #415/#416 and their original readouts separate.

## Verification

The independent prompt parser and graph solver checked all 1,536 answers, both signed terminal paths, the paired byte layout and all eight query/binding coordinates. The existing Native engine/grounding harness also agreed on all 1,536 records. The existing G3 Native B2 reader with the Qwen 3.5 9B tokenizer skipped zero rows. See `ENGINE.txt` and `NATIVE.txt`.

For each world and language, group the coordinates after dropping one of person, trait or root assignment. Each resulting bucket contains two different gold labels. Any prediction invariant to that axis can score at most 4/8 rows and 0/1 complete groups, even when it knows the world and the two other axes. The generator intentionally reuses one wording pattern and one equal-depth topology per depth. These scores diagnose those invariances in this panel and do not measure broad wording or proof-topology transfer.

The pinned #397 base and two #414 training files total 89,598 file rows, counting reused rows in those files. The four frozen #415/#416 key files total another 4,608 rows. The overlap audit found zero world-key or normalized formal, prompt or premise matches against those pinned files. The audit measures exact normalized matches within that scope.

```sh
python -B build.py --out /tmp/g3-equal-depth-rebuild
diff -qr data /tmp/g3-equal-depth-rebuild
python -B verify.py | cmp - AUDIT.json
python -B overlap.py | cmp - OVERLAP.json
```

Original synthetic material, CC0-1.0. The data manifest pins SHA-256 and row counts for the four generated files.
