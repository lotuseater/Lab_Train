"""Assemble the exact pinned W72 evidence mix without rewriting any rows."""
import argparse
from collections import Counter
import gzip
import hashlib
import io
import json
from pathlib import Path
import random

SHA = {
    "w72/train.jsonl.gz": "08b7d3d941cb771b9e1a95f3bc0301fc9f7da43d64af0defc520a92d8ccb4fbd",
    "w72/dev.jsonl.gz": "21a0dc071b9e0920b9bc819fef0e5a301e840b17d95043b9e31cf393e6703a84",
    "w72/held_all.jsonl.gz": "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8",
    "w72/other.jsonl.gz": "975ab9ecdfadb34b061dc77dcaeac131788fc885c7bbc2569f0fd680261e3bd2",
    "w72-chance-evidence/data/train.jsonl.gz": "dc787058e29d802d99e9a3d8e8a0125eef272ee694afaaf53cb4657dfa255170",
    "w72-chance-evidence/data/dev.jsonl.gz": "0204ae7ea7e5d220006fe4dbb654dfdfe1d7a698da508c8c9bcd65652242d0b3",
    "w72-chance-evidence/data/held_evidence.jsonl.gz": "7f129d9efc824401cc6eefe21bef6ab51c49e1cb0f36a68fc5d91623bfd44818",
    "w72-tollens/data/held_tollens.jsonl.gz": "9ef42f0f3d4b86d317eab4fc9d8043af1387dfafc60ff093d9fa3dbba4a570a2",
}
SPLITS = {
    "train": ("w72/train.jsonl.gz", "w72-chance-evidence/data/train.jsonl.gz"),
    "dev": ("w72/dev.jsonl.gz", "w72-chance-evidence/data/dev.jsonl.gz"),
    "held_all": ("w72/held_all.jsonl.gz",),
    "other": ("w72/other.jsonl.gz",),
    "held_evidence": ("w72-chance-evidence/data/held_evidence.jsonl.gz",),
    "held_tollens": ("w72-tollens/data/held_tollens.jsonl.gz",),
}
SEED = 12235


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def rows(payload):
    return gzip.decompress(payload).split(b"\n")[:-1]


def load(root):
    files = {path: (root / path).read_bytes() for path in SHA}
    for path, payload in files.items():
        if digest(payload) != SHA[path]:
            raise ValueError(f"source digest mismatch: {path}")
        plain = gzip.decompress(payload)
        if not plain.endswith(b"\n") or any(not r for r in plain.split(b"\n")[:-1]):
            raise ValueError(f"expected complete JSONL lines: {path}")
    return files


def compact(records):
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=9, mtime=0) as archive:
        archive.write(b"\n".join(records) + b"\n")
    return buffer.getvalue()


def build(root, out):
    original = load(root)
    out.mkdir(parents=True, exist_ok=True)
    report = {"source_sha256": SHA, "train_shuffle_seed": SEED, "files": {}}
    for split, sources in SPLITS.items():
        records = [line for path in sources for line in rows(original[path])]
        if split == "train":
            random.Random(SEED).shuffle(records)
        payload = compact(records) if len(sources) > 1 else original[sources[0]]
        filename = f"{split}.jsonl.gz"
        (out / filename).write_bytes(payload)
        parsed = list(map(json.loads, records))
        report["files"][filename] = {
            "rows": len(records), "sha256": digest(payload), "sources": list(sources),
            "subjects": dict(sorted(Counter(r["subject"] for r in parsed).items())),
            "evidence_family_depth": dict(sorted(Counter(
                f"{r['family']}/{r['depth']}" for r in parsed if "case_type" in r
            ).items())),
        }
    (out / "MANIFEST.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    home = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=home.parent)
    cli.add_argument("--out", type=Path, default=home / "data")
    args = cli.parse_args()
    build(args.source, args.out)
