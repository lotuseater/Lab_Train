"""Check the optional supplement against the exact refresh bank inventory."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from verify import read


def norm(s):
    return " ".join(unicodedata.normalize("NFC", s).casefold().split())


def keys(row):
    formal = re.sub(r"\s+", "", row["formal"].split("=>", 1)[0])
    return row.get("world_id") or row.get("group_id"), formal, norm(row["prompt"])


def audit(repo, revision, directory):
    rows = [r for arm in ("plain", "crossed") for r in read(directory / f"{arm}-train.jsonl.gz")]
    keysets = list(map(set, zip(*(keys(r) for r in rows), strict=True)))
    prefix = "reasoning-formal-refresh-20261230/data/"
    files = subprocess.check_output(["git", "-C", repo, "ls-tree", "-r", "--name-only", revision, prefix], text=True)
    report = {}
    for name in files.splitlines():
        if not name.endswith(".jsonl.gz"):
            continue
        blob = subprocess.check_output(["git", "-C", repo, "show", f"{revision}:{name}"])
        lines = gzip.decompress(blob).splitlines()
        hits = [0, 0, 0]
        for line in lines:
            for i, key in enumerate(keys(json.loads(line))):
                hits[i] += key in keysets[i]
        assert hits == [0, 0, 0], (name, hits)
        report[name] = {"sha256": hashlib.sha256(blob).hexdigest(), "rows": len(lines),
                        "world_key_matches": hits[0], "formal_matches": hits[1], "prompt_matches": hits[2]}
    assert len(report) == 10, len(report)
    return {"source_revision": revision, "sources": report}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo")
    cli.add_argument("revision")
    args = cli.parse_args()
    directory = Path(__file__).resolve().parent / "data"
    print(json.dumps(audit(args.repo, args.revision, directory), indent=2, sort_keys=True))
