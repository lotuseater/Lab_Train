# Narrow implication cycles, held diagnostic

BOARD 13662 and 13675. The wide #481 panel has three to seven positive implication rules starting at the same trait in most rows. The saved A comparison exposed large logic-register values on both rings and cuts. This separate, evaluation-only panel caps positive implication in-degree and out-degree at two in every example. Each ring/cut pair has the same number of rules, preserves the outgoing rule count of every trait, and changes exactly one implication consequent. The cut position varies on the proof path.

64 independent worlds cover lengths 2–5 evenly. Each world crosses two topologies, two reasoning directions and four evidence conditions (16 examples). The 1,024 formal tasks have 192 true, 192 false and 640 unknown labels, with 1,024 Ukrainian and 1,024 English renderings. In 256 examples the queried trait is on a cycle and remains genuinely unknown.

| Evidence | Ring | Cut |
| --- | --- | --- |
| Seeded forward fact or explicit denial | Settled | Unknown |
| Same seed assigned to the other person | Unknown | Unknown |
| Same person's signed fact on a disconnected branch | Unknown | Unknown |
| Valid inference along an unaffected branch | Settled | Settled |

The seeded, off-person and detached cases keep the query and fact polarity fixed. In the detached condition the root is disconnected from the queried component even though its fact is about the same person. The verifier checks these edits on formal records and both languages. Matched ring/cut prompts keep the question and all but one premise line identical. Native input format is the existing exact Stage A formal split. Language input contains only opaque ID and prompt. The key stays scoring-side.

Worlds are new and use separately authored wording and badge vocabularies. The manifest pins the graph-signature screen against #432/#474 TRAIN, both #481 splits and the #482 Boolean witnesses. Full positive-implication graph signatures and formal tasks are distinct across independent worlds. The generator and verifier never use held97 data. The panel is held-only and does not change the #481 bank, queued training or any hard/soft interface.

## Fixed-weight readout

Stage `data/held_narrow.jsonl.gz` under the Native evaluation split name `held_narrow` with the manifest SHA-256. Include the same split in both arms when comparing the saved A weights with logic registers on and off. The existing Native reader picks up extra splits passed in its pinned digest arguments. Use the stored predictions at rounds 1, 8, 16, 24 and 32. Group by `world_id`, evidence, direction and length. Report early-correct to late-wrong transitions and finite-logit coverage for matched rings and cuts. For fixed-label conditions report paired ring/cut disagreement. For seeded pairs require both answers correct. Report complete-world coverage alongside row counts, and keep the old broad and #481 readouts distinct. The dataset check does not establish how a trained model performs.

## Reproduce

```sh
dir=reasoning-narrow-cycles-held-20270101
tmp=$(mktemp -d)
python -B "$dir/build_panel.py" --repo . --out "$tmp"
diff -qr "$dir/data" "$tmp"
python -B "$dir/verify_panel.py" "$tmp" | cmp - "$dir/ORACLE.json"
gzip -dc "$tmp/held_narrow.jsonl.gz" | /path/to/expanded-native-check | cmp - "$dir/NATIVE.json"
```

The independent exact Boolean valuation oracle and the #432 Native C++23 engine and typed query compiler agreed on all 1,024 rows.
