#!/usr/bin/env python3
"""Stage the exact axis-chart-qa-v1 train and held splits for axis_mix."""

import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ARCHIVE_SHA256 = "ed5fb2711cdf984f29ac4cfe068c09d23320e662d7ead665632957145ddb7cbe"
SPLITS = ("train", "held")


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def selected_payloads(archive):
    manifest = json.loads(archive.read("manifest.json"))
    payload = manifest["sha256"]
    if manifest["schema"] != "axis-chart-qa-v1" or set(archive.namelist()) != set(payload) | {"manifest.json"}:
        raise ValueError("archive manifest or members differ")
    selected = {}
    for path, checksum in payload.items():
        parts = PurePosixPath(path).parts
        if not parts or parts[0] not in SPLITS:
            continue
        if parts != (parts[0], "rows.jsonl") and (
            len(parts) != 3 or parts[1] != "images" or
            len(parts[2]) != 28 or not parts[2].endswith(".png") or
            any(c not in "0123456789abcdef" for c in parts[2][:-4])
        ):
            raise ValueError(f"unexpected member path {path}")
        selected[path] = checksum
    if any(f"{split}/rows.jsonl" not in selected for split in SPLITS):
        raise ValueError("missing required row file")
    return selected


def verify(root, payload):
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != set(payload):
        raise ValueError("staged tree has missing or unexpected files")
    for relative, expected in payload.items():
        path = root / relative
        if path.is_symlink() or digest(path) != expected:
            raise ValueError(f"staged payload mismatch: {relative}")


def materialize(source, destination):
    if digest(source) != ARCHIVE_SHA256:
        raise ValueError("wrong source archive SHA-256")
    parent = destination.parent
    if not parent.is_dir():
        raise ValueError("destination parent must exist")
    if destination.is_symlink():
        raise ValueError("destination is a symlink")
    with zipfile.ZipFile(source) as archive:
        payload = selected_payloads(archive)
        if destination.exists():
            verify(destination, payload)
        else:
            with tempfile.TemporaryDirectory(prefix=".axis-chart-", dir=parent) as temporary:
                root = Path(temporary) / "bank"
                for relative in payload:
                    part = root / relative
                    part.parent.mkdir(parents=True, exist_ok=True)
                    part.write_bytes(archive.read(relative))
                verify(root, payload)
                root.rename(destination)
    return {
        "archive_sha256": ARCHIVE_SHA256,
        "axis_root": str(destination.resolve()),
        "members": len(payload),
        "train_rows_sha256": payload["train/rows.jsonl"],
        "held_rows_sha256": payload["held/rows.jsonl"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--archive", type=Path, default=Path(__file__).with_name("axis-chart-qa-v1.zip"))
    args = parser.parse_args()
    try:
        print(json.dumps(materialize(args.archive, args.destination), sort_keys=True))
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f"axis chart staging: {error}\n")


if __name__ == "__main__":
    main()
