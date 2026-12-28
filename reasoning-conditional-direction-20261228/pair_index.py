"""Export the fixed direction-pair IDs without verdicts or answer text."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from score import index, read

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUTPUT = DATA / "held-direction-pairs.json"


def build(data):
    manifest = json.loads((data / "MANIFEST.json").read_text())["files"]
    sources = {"input": "held-input.jsonl.gz", "key": "held-key.jsonl.gz"}
    records = {}
    pinned = {}
    for role, filename in sources.items():
        path = data / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        records[role] = index(read(path))
        pinned[role] = {"file": filename, "rows": len(records[role]), "sha256": digest}
        if {"rows": len(records[role]), "sha256": digest} != manifest[filename]:
            raise ValueError(f"frozen #278 source disagrees with manifest: {filename}")

    if records["input"].keys() != records["key"].keys():
        raise ValueError("held inputs and keys have different row IDs")

    cells = defaultdict(dict)
    for key in records["key"].values():
        cell = key["group_id"], key["language"], key["complement"], key["none"]
        direction = key["reverse"]
        if direction in cells[cell]:
            raise ValueError(f"duplicate direction member: {cell}")
        cells[cell][direction] = key

    pairs = []
    for (group, language, complement, none), members in sorted(cells.items()):
        if members.keys() != {0, 1}:
            raise ValueError(f"incomplete direction pair: {group}")
        forward, reverse = members[0], members[1]
        if forward["verdict"] == reverse["verdict"]:
            raise ValueError(f"direction pair does not change verdict: {group}")
        pairs.append(
            {
                "id": f"{group}/{language}/{complement}/{none}",
                "group_id": group,
                "language": language,
                "forward_id": forward["id"],
                "reverse_id": reverse["id"],
            }
        )
    if Counter(pair["language"] for pair in pairs) != {"en": 72, "uk": 72}:
        raise ValueError("unexpected language count for frozen #278 panel")
    return {"schema_version": 1, "sources": pinned, "pairs": pairs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(build(DATA), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
