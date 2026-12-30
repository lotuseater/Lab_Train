"""Check swap rows against the three pinned G3/repaired training banks."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from verify import HOME

BASES = (
    "reasoning-formal-refresh-20261230/data/train.jsonl.gz",
    "reasoning-g3-polarity-20261230/plain/train.jsonl.gz",
    "reasoning-g3-polarity-20261230/crossed/train.jsonl.gz",
)
REV = "aa2d9167dfffa09d68912577ec61077605273415"


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def keys(row):
    prompt = row["prompt"]
    premise = prompt.encode()[:row["statement_ends"][-1]].decode()
    return (row.get("world_id", row.get("group_id", "")),
            re.sub(r"\s+", "", row["formal"].split("=>")[0]), norm(prompt), norm(premise))


if __name__ == "__main__":
    swapped = [
        json.loads(line) for lang in ("en", "uk")
        for line in gzip.decompress((HOME / "data" / f"held_{lang}.jsonl.gz").read_bytes()).splitlines()
    ]
    expected = list(map(set, zip(*(keys(r) for r in swapped), strict=True)))
    report = {}
    for file in BASES:
        payload = subprocess.check_output(["git", "-C", str(HOME), "show", f"{REV}:{file}"])
        lines = list(map(json.loads, gzip.decompress(payload).splitlines()))
        hits = [0] * 4
        for row in lines:
            for i, key in enumerate(keys(row)):
                hits[i] += key in expected[i]
        assert hits == [0] * 4, (file, hits)
        report[file] = {"sha256": hashlib.sha256(payload).hexdigest(), "rows": len(lines),
                        "matches": dict(zip(("world", "formal", "prompt", "premise"), hits, strict=True))}
    print(json.dumps({"source_commit": REV, "banks": report}, indent=2, sort_keys=True))
