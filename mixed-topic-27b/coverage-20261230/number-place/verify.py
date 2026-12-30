"""Verify exact arithmetic and split and pairing invariants from serialized text."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent / "data"
manifest = json.loads((root / "MANIFEST.json").read_bytes())
pairs = {}
semantics = {}
for name, pin in manifest["files"].items():
    payload = (root / name).read_bytes()
    assert hashlib.sha256(payload).hexdigest() == pin["sha256"]
    rows = [json.loads(line) for line in payload.splitlines()]
    assert len(rows) == pin["rows"] == (160 if name.startswith("held") else 320)
    assert len({r["id"] for r in rows}) == len({r["prompt"] for r in rows}) == len(rows)
    assert Counter(r["language"] for r in rows) == {"en": len(rows) // 2, "uk": len(rows) // 2}
    held = name.startswith("held")
    values = Counter()
    joined = {}
    for row in rows:
        start, a, b = map(int, re.findall(r"[0-9]+", row["prompt"]))
        add, remove = (b, a) if held else (a, b)
        # Check each transition, including the subtraction-first held prompts.
        middle = start - remove if held else start + add
        result = middle + add if held else middle - remove
        assert min(start, middle, result) >= 0 and int(row["response"]) == result
        if not held:
            assert not any(40 <= n <= 59 for n in (start, add, remove, result))
        values[result] += 1
        joined[row["id"]] = (start, add, remove, result)
    assert len(values) == 20 and set(values.values()) == {len(rows) // 20}
    pairs[name] = joined
    semantics[name] = set(joined.values())
for left, right, shift in (("train-control", "train-role", 20),
                           ("held-two-digit", "held-three-digit-control", 80),
                           ("held-two-digit", "held-three-digit-role", 100)):
    a, b = pairs[f"{left}.jsonl"], pairs[f"{right}.jsonl"]
    assert a.keys() == b.keys()
    for key, (start, plus, minus, value) in a.items():
        assert b[key] == (start + shift, plus, minus, value + shift)
for name, train in semantics.items():
    if name.startswith("train"):
        assert all(not train & held for tag, held in semantics.items() if tag.startswith("held"))
print("1,120 rows: exact arithmetic, paired +20 shift, held 40–59 and unseen held operation tuples verified")
