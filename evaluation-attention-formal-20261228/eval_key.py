"""Export the answer-only evaluator key from the exact frozen #284 panel."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_SHA = "b0957d1c5da78db02c8f7b1644d21d1d91d4e065ad42380c33e48185de4b4da0"
SOURCE_NAME = "held_all.jsonl.gz"
KEY_NAME = "eval-key.jsonl.gz"
ROWS = 4096


def make_key(source, out):
    source_bytes = source.read_bytes()
    if hashlib.sha256(source_bytes).hexdigest() != SOURCE_SHA:
        raise ValueError(
            "source must be the byte-identical Lab_Train #284 held_all.jsonl.gz"
        )
    records = []
    seen_ids, seen_worlds = set(), set()
    categories = Counter()
    for line in gzip.decompress(source_bytes).splitlines():
        original = json.loads(line)
        ident, world = original["id"], original["world_id"]
        if ident in seen_ids or world in seen_worlds:
            raise ValueError("the #284 screen has one unique ID and row per world")
        seen_ids.add(ident)
        seen_worlds.add(world)
        answer = original["answer"]
        if not isinstance(answer, str) or answer != answer.strip() or not answer:
            raise ValueError("expected a canonical native answer string")
        family = original["subject"]
        categories[family] += 1
        records.append(
            {
                "id": ident,
                "world_id": world,
                "answer": answer,
                "family": family,
                "language": original["language"],
                "length": original["length"],
            }
        )
    if len(records) != ROWS:
        raise ValueError(f"expected {ROWS} rows from the fixed panel")
    raw = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records
    ).encode()
    packed = gzip.compress(raw, mtime=0)
    out.mkdir(parents=True, exist_ok=True)
    (out / KEY_NAME).write_bytes(packed)
    manifest = {
        "source": {"file": SOURCE_NAME, "sha256": SOURCE_SHA},
        "key": {
            "file": KEY_NAME,
            "sha256": hashlib.sha256(packed).hexdigest(),
            "jsonl_sha256": hashlib.sha256(raw).hexdigest(),
            "rows": len(records),
        },
        "family_counts": categories,
    }
    (out / "EVAL-KEY.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE / "data" / SOURCE_NAME)
    parser.add_argument("--out", type=Path, default=HERE / "eval")
    args = parser.parse_args()
    make_key(args.source, args.out)
