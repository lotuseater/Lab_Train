# Compact proof-depth surface

Follow-up to BOARD 11639 and Lab_Train #390. This renders the same medium-depth EN/UK signed-rule worlds with a short register and explicit rule block. It introduces zero additional worlds. Every ID, fact owner, antecedent and conclusion, query, answer and held split agrees with the pinned #390 files. A second parser verifies the actual compact text before re-running CNF and exact proof-depth checks. Keep the original prose as a separate view with the same world IDs, and group all views together. Never add both surfaces as independent dose.

Local Stage C TextReader at cap 512 retains all 1,792 train prompts and answers (maximum 460 total tokens). The compact held set still requires its own cap: 512 truncates 16 prompts; 768 preserves all 512 (maximum 578 total tokens). Use at least 768 for a compact held read and qualify the actual inference wrapper and device tokenizer. The original #390 prose held remains the registered independent view. The compact form trades natural phrasing for an explicit notation and should not be interpreted as proving prose retention.

```sh
python -B render.py --out /tmp/depth-compact
diff -qr data /tmp/depth-compact
python -B check.py
```

The tokenizer comparison uses the #388 local native layout tool. For held, join each key row with its prompt for the offline layout check only. Never send the key to generation. Original synthetic civilian material, CC0-1.0. No native catalog or T1 change.
