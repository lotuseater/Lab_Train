"""Materialize the catalog-ready banks from the pinned supplement and refresh bytes."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

from build import mix

HERE = Path(__file__).resolve().parent


def checked(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"digest mismatch: {path}")
    return raw


def materialize(refresh, out):
    audit = json.loads((HERE / "OVERLAP.json").read_bytes())
    baseline = {Path(path).name: checked(refresh / Path(path).name, pin["sha256"])
                for path, pin in audit["sources"].items()}
    train = gzip.decompress(baseline.pop("train.jsonl.gz"))
    if len(baseline) != 9:
        raise ValueError("need all nine pinned evaluation splits")
    extras = json.loads((HERE / "data/MANIFEST.json").read_bytes())["files"]
    expected = {arm: (int(rows), sha) for arm, rows, sha in
                (line.split() for line in (HERE / "MIX-PINS.txt").read_text().splitlines())}
    banks, manifest = {}, {"refresh_train_sha256": audit["sources"][
        "reasoning-formal-refresh-20261230/data/train.jsonl.gz"
    ]["sha256"], "banks": {}}
    for arm in ("plain", "crossed"):
        name = f"{arm}-train.jsonl.gz"
        extra = gzip.decompress(checked(HERE / "data" / name, extras[name]["sha256"]))
        mixed = mix(train, extra)
        rows, sha = expected[arm]
        if hashlib.sha256(mixed).hexdigest() != sha or (train + extra).count(b"\n") != rows:
            raise ValueError(f"{arm} mix does not match #413")
        banks[arm] = {**baseline, "train.jsonl.gz": mixed}
        manifest["banks"][arm] = {"train_rows": rows, "files": {
            name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(banks[arm].items())
        }}
    for arm, files in banks.items():
        bank = out / arm
        bank.mkdir(parents=True, exist_ok=True)
        for name, raw in files.items():
            (bank / name).write_bytes(raw)
    (out / "BANK-PINS.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", type=Path, default=HERE.parent / "reasoning-formal-refresh-20261230/data")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    materialize(args.refresh, args.out)
