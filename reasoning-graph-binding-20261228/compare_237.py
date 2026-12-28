"""Measure the arithmetic-sign shortcut against the unchanged #237 exports."""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent / "reasoning-conjunction-20261228"


def main():
    # This standalone entry point uses #237's own parser and scorer.
    sys.path.insert(0, str(ROOT))
    from audit_text import parse
    from score import first_line, read_rows

    data = ROOT / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    files = manifest["files"]
    for name, pin in files.items():
        if hashlib.sha256((data / name).read_bytes()).hexdigest() != pin["sha256_gzip"]:
            raise ValueError(f"#237 source digest mismatch: {name}")
    result = {}
    for split in ("train", "held"):
        held = split == "held"
        source = data / ("held-input.jsonl.gz" if held else "train.jsonl.gz")
        keys = {row["id"]: row for row in read_rows(data / "held-key.jsonl.gz")} if held else {}
        right = 0
        n = 0
        for row in read_rows(source):
            key = keys.pop(row["id"]) if held else row
            language = key["language"]
            facts, _ = parse(row["prompt"], language)
            first, second = (value > 0 for value in facts[-2:])
            label = 0 if first and second else 1 if not first and not second else 2
            text = ("true", "false", "unknown") if language == "en" else ("так", "ні", "невідомо")
            right += text[label] == first_line(key["answer"] if held else row["response"])
            n += 1
        if keys:
            raise ValueError("unjoined #237 held keys")
        result[split] = {"rows": n, "arithmetic_sign_rule_right": right}
    print(json.dumps({"source_merge": "e7a0f39e52af1552cef1b6d10ac96e1d912a0131",
                      "source_artifacts": files, "splits": result}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
