"""Freeze one Stage C ledger text stream and one scorer-only held key."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCES = {
    "alias-ledger-support": (
        "259",
        "ee342de1433ff415a6ddb8bef9b06d98ba9a4e43dffd4dbd2ad834cc2ef2ac5d",
    ),
    "alias-slot-control": (
        "261",
        "06c41f4aa903689b97e29d505414bb2416c35135154cde9e0cf92f6ac3a87cc8",
    ),
    "asof-ledger-versions": (
        "263",
        "0e85a4075640acb1b34ff666c397abea0c6dded529d881d66fd151ea74c6ac23",
    ),
    "shared-cutoff-gaps": (
        "266",
        "e7a14c82b4c83cb6af3c6a4419d90fe75e6f15b122ceb6ed1966f333995d897e",
    ),
    "uncertain-shared-cutoff": (
        "267",
        "ba630404b41a282abe38d8e26bd17f583814aa821aa46fc0b790bbcc2de52b0c",
    ),
    "scope-reinstatement": (
        "268",
        "5299863edeb34b78db4704d3b3636c01108dc6b1e5f61c3eaf03fffb687d6e7b",
    ),
}
FILES = ("train.jsonl.gz", "held-input.jsonl.gz", "held-key.jsonl.gz")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    open_file = gzip.open if path.suffix == ".gz" else open
    with open_file(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def index(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate row ID")
    return result


def folder(family):
    return ROOT / f"reasoning-{family}-20261228"


def emit(path, rows):
    payload = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    )
    blob = gzip.compress(payload.encode(), mtime=0)
    path.write_bytes(blob)
    return {"rows": len(rows), "sha256": digest(blob)}


def source_data(family, pin):
    root = folder(family)
    manifest = (root / "data" / "MANIFEST.json").read_bytes()
    if digest(manifest) != pin:
        raise ValueError(f"wrong source manifest: {family}")
    manifest = json.loads(manifest)
    if manifest.get("license") != "CC0-1.0":
        raise ValueError(f"unexpected source license: {family}")
    data = {}
    for name in FILES:
        expected = manifest["files"][name]
        path = root / "data" / name
        if digest(path.read_bytes()) != expected["sha256"]:
            raise ValueError(f"wrong source bytes: {family}/{name}")
        rows = read(path)
        if len(rows) != expected["rows"]:
            raise ValueError(f"wrong source row count: {family}/{name}")
        data[name] = rows
    return data, {name: manifest["files"][name] for name in FILES}


def panel(out):
    out.mkdir(parents=True, exist_ok=True)
    train, prompts, keys = [], [], []
    provenance = {}
    groups = defaultdict(set)
    counts = defaultdict(Counter)
    for family, (pr, pin) in SOURCES.items():
        data, files = source_data(family, pin)
        tr = data[FILES[0]]
        h = index(data[FILES[1]])
        k = index(data[FILES[2]])
        if h.keys() != k.keys() or index(tr).keys() & h.keys():
            raise ValueError(f"source split is not exact: {family}")
        provenance[family] = {"pr": pr, "source_manifest_sha256": pin, "files": files}
        for row in tr:
            if not row["prompt"].strip() or not row["response"].strip():
                raise ValueError(f"empty training text: {row['id']}")
            train.append({**row, "source_family": family})
            groups[family, "train"].add(row["group_id"])
            counts[family][f"train_{row['language']}"] += 1
        for ident, row in h.items():
            key = k[ident]
            prompts.append({"id": ident, "prompt": row["prompt"]})
            keys.append({**key, "source_family": family})
            groups[family, "held"].add(key["group_id"])
            counts[family][f"held_{key['language']}"] += 1
    ti, hi, ki = index(train), index(prompts), index(keys)
    if ti.keys() & hi.keys() or hi.keys() != ki.keys():
        raise ValueError("inconsistent combined row inventory")
    if {row["group_id"] for row in train} & {row["group_id"] for row in keys}:
        raise ValueError("group crosses combined split")
    for family in SOURCES:
        for split in ("train", "held"):
            counts[family][f"{split}_worlds"] = len(groups[family, split])
    # Stable row-level permutation avoids making adjacent counterfactual targets a data feature.
    train.sort(key=lambda row: digest(("ledger-family-v1/train/" + row["id"]).encode()))
    prompts.sort(
        key=lambda row: digest(("ledger-family-v1/held/" + row["id"]).encode())
    )
    keys = [ki[row["id"]] for row in prompts]
    files = {
        name: emit(out / name, rows)
        for name, rows in zip(FILES, (train, prompts, keys), strict=True)
    }
    manifest = {
        "version": "ledger-text-family-v1",
        "license": "CC0-1.0",
        "sources": provenance,
        "counts": counts,
        "files": files,
        "packed_text_field": "prompt plus LF plus response (native default text field)",
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    panel(p.parse_args().out)
