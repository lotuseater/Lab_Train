"""Diagnostic only. Isolate exposure to the same 192 signed rule rows."""

import gzip
import json
from pathlib import Path

for src in ("base", "varied"):
    out = Path("focus" + src)
    out.mkdir(exist_ok=True)
    with gzip.open(Path(src) / "train.jsonl.gz") as f:
        rows = [
            r
            for r in map(json.loads, f)
            if r["wording"]["language"] == "uk"
            and any(op == "r_if" for op, _ in r["statements"])
        ]
    assert len(rows) == 192
    (out / "train.jsonl.gz").write_bytes(
        gzip.compress(
            "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode(),
            mtime=0,
        )
    )
