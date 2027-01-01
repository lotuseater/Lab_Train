# Bilingual implication cycles

BOARD 13626 and 13632. This optional Stage A supplement teaches that implications around a cycle do not supply a starting fact. The same invented register supports forward entailment, backward refutation from explicit negation, and genuine unknown under open-world semantics.

| Split | Graph worlds | Formal rows | EN prompts | UK prompts |
| --- | ---: | ---: | ---: | ---: |
| Train | 192 | 2,304 | 2,304 | 2,304 |
| Fresh held | 64 | 768 | 768 | 768 |

Each split equally covers cycle lengths 2–5 and both inference directions. Each world contains all 12 combinations of cyclic or matched acyclic rules, forward or backward queries, and one of three evidence conditions. The seeded pair changes its answer when one implication consequent is redirected off the cycle. The off-person pair retains the signed premise for a different person and leaves the query unknown for either topology. The branch pair checks a valid inference that survives the same edit. Every sibling pair preserves the query, ordering and all other premise bytes. Each direction has equal numbers of settled and unknown answers. Overall the class ratio is 25% true, 25% false, and 50% unknown in both splits. Among training rows, 960 have a query on the cycle and 384 of those are unknown.

Worlds differ in extras, wiring, wording and lexical assignments. The split uses separate seeds, English/Ukrainian lexicons and wording resources. Directed positive-rule graph color refinement excludes signatures seen in another world, either split or the pinned #432/#474 TRAIN inputs. Isomorphic directed graphs would share their signature and be rejected. This checks full positive-rule topology, rather than excluding the cycle motif present in both sets. The verifier also checks formal task identities, bilingual prompt bytes and cross-split question text. Historical held97 data and labels were never consulted to construct or verify the new panel.

`data/train/formal.jsonl.gz` contains one row per formal example. Join the two renderings in `train/bilingual.jsonl.gz` by removing the final `/en` or `/uk` from the ID. These renderings count as one formal task with two language observations. The held language runner consumes only `held/input.jsonl.gz` with `id,prompt`. Join `held/key.jsonl.gz` by ID only in scoring, and group by world. The formal interpreter's held key is `held/formal-key.jsonl.gz`.

## Reproduce checks

```sh
dir=reasoning-cyclic-implications-20270101
tmp=$(mktemp -d)
python -B "$dir/build.py" --repo . --out "$tmp/data"
diff -qr "$dir/data" "$tmp/data"
python -B "$dir/verify.py" "$tmp/data" | cmp - "$dir/ORACLE.json"
gzip -dc "$dir/data/train/formal.jsonl.gz" "$dir/data/held/formal-key.jsonl.gz" \
  | /path/to/expanded-native-check | cmp - "$dir/NATIVE.json"
```

The independent checker exhaustively filters complete Boolean valuations. Native verification used the same C++23 exact engine and Stage A typed compiler as #432, pinned to Learning Lab `b491b0aedde556f2aafd9f569ae9817bd6921698`, with CPU LibTorch 2.16. The Native compiled query class and exact solve agreed on all 3,072 fresh rows and all 50,931 rows of the composed train bank. Check the combined train receipt with `COMPOSED-NATIVE.json`.

## Opt-in Native registration

`formal-v1-w72-refresh-expanded-cyclic-implication-v1` is recorded in `data/MANIFEST.json`. For a future matched comparison, run the following with `--arm control` and `--arm cyclic`, using separate new stage directories.

```sh
python -B "$dir/register.py" \
  --parent reasoning-formal-expanded-20270101/data \
  --arm cyclic --out /path/to/new/cyclic-stage-bank
```

The command prints the pinned Native `formal-run` argument fragment. Both arms reference the same original scoring blobs plus the new formal `held_cyclic` split. The existing scoring blobs are referenced without reading or duplicating them at registration. The treatment appends only the new formal TRAIN gzip member to immutable #432; the #474 omission condition remains separate. The archive can be reproduced with a byte concatenation. The base arm is byte-identical to #432. No model, active B2 job, queue or baseline recipe participates in dataset qualification.

For a later approved test, use the same saved A parent, Native source, rounds, seed and update budget. Report accuracy at rounds 1/8/16/24/32 and correct-early-to-wrong-late transitions, broken out by cycle length, evidence and query direction. Score complete worlds as well as individual rows, and retain the existing ordinary-topic gates. A compiler or data QA pass does not establish a model improvement.
