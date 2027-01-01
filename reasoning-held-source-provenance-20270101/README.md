# Held source provenance and path multiplicity

BOARD 13642 and 13645. The pinned TRAIN audit finds zero cycles of positive unary implications in #432 (16,477 logic rows) and #474 (480 rows). #481 already supplies 1,152 rows with such a cycle, including 960 whose query lies on it (192 true, 384 false, 384 unknown). In #481, the ring/cut pairs preserve signed fact slots and the question. The seeded pair changes source-to-query reachability in all 384 cases. The 384 branch and 384 off-person pairs preserve their label, but #481 has no repeated source-ID representation or matched diamond. Its labels do not identify a probability mechanism.

## Panel

24 held worlds, 360 matched graph cases, 720 English/Ukrainian prompts. Each world has a single-path DAG, a diamond with two simple paths, and a reachable directed cycle. The graphs have the same rule count and identical full forward-reachability sets from all four possible source roots. Only one rule changes between consecutive topology variants. Every graph is crossed with five source arrangements:

| Arrangement | Distinct reachable reports | Probability at activation 20% |
| --- | ---: | ---: |
| Both placements unreachable | 0 | 0% |
| One ID copied to two reachable placements | 1 | 20% |
| One reachable ID and one unreachable ID | 1 | 20% |
| Two independent reachable IDs | 2 | 36% |
| Two independent reachable IDs, consistently renamed | 2 | 36% |

The per-world activation rate is 10%, 20%, 30% or 40%, with six worlds at each rate. Different IDs activate independently. Copies of a single ID share an event. The generator uses the exact complement product over reachable distinct IDs. The verifier independently enumerates source events and runs a breadth-first graph search for every assignment, checks source sets and exact probabilities, and checks every topology and ID-rename pair. Directed positive-rule graph fingerprints are distinct across worlds and from the pinned #432/#474/#481 TRAIN files. This is held-only. No historical held97 payload or key was used.

## Fixed-weight handoff

For a probability-capable language path, pass only `data/held-input.jsonl.gz` to the model. It has opaque IDs and complete prompts. The scorer joins `data/held-key.jsonl.gz` by dropping the language suffix from the ID. Score source count and exact percentage separately. Calculate paired changes from single to diamond to cycle at fixed source arrangement, alias to independent at fixed topology, and original to renamed IDs. Report complete paired families per independent world and language. Keep the missing-root probes and existing #481 gates in the readout.

For saved typed Stage A, `data/held-native-witness.jsonl.gz` contains separate exact-logic reachability probes for each root, both forward entailment and backward rejection from explicit negation. At fixed weights, compare rounds 1/8/16/24/32 on the same structural witness across graph variants. The 576 witnesses compile and solve in the same C++23 exact engine and typed target checker used by #432. Typed Stage A has no native query representation for these correlated report probabilities, so its logic outputs and logits only diagnose topology sensitivity. No model readout or training is included.

## Reproduce

```sh
dir=reasoning-held-source-provenance-20270101
tmp=$(mktemp -d)
python -B "$dir/audit_train.py" | cmp - "$dir/TRAIN-AUDIT.json"
python -B "$dir/build.py" --repo . --out "$tmp"
diff -qr "$dir/data" "$tmp"
python -B "$dir/verify.py" "$tmp" | cmp - "$dir/ORACLE.json"
gzip -dc "$tmp/held-native-witness.jsonl.gz" | /path/to/expanded-native-check | cmp - "$dir/NATIVE.json"
```
