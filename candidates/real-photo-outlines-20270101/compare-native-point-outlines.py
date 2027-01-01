#!/usr/bin/env python3
"""Score an exact Native held dump at the packaged photo resolution."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def by_id(rows):
    keyed = {row["id"]: row for row in rows}
    if len(keyed) != len(rows):
        raise ValueError("duplicate row ID")
    return keyed


def image_bytes(path, expected, size, mode):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"asset digest changed: {path}")
    with Image.open(path) as image:
        if list(image.size) != size or image.format != "PNG":
            raise ValueError(f"asset frame changed: {path}")
        decoded = image.convert(mode)
        if mode == "L":
            decoded = decoded.point(lambda value: 1 if value else 0)
        return base64.b64encode(decoded.tobytes()).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-result", required=True, type=Path)
    parser.add_argument("--held", required=True, type=Path, help="pack.py's held directory")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    repo = here.parents[1]
    bank = repo / "candidates/real-photo-point-authority-v1"
    photos = json.loads((bank / "sources.json").read_text())["photos"]
    lookup = {row["image_sha256"]: row for row in photos if row["split"] == "held"}
    report = json.loads(args.native_result.read_text())
    identity = report["picture_stream"]["open_identity"]
    for name, field in (("inputs.jsonl", "held_inputs_sha256"), ("targets.jsonl", "held_targets_sha256")):
        if hashlib.sha256((args.held / name).read_bytes()).hexdigest() != identity[field]:
            raise ValueError(f"Native held digest mismatch: {name}")
    inputs = by_id(read_lines(args.held / "inputs.jsonl"))
    targets = by_id(read_lines(args.held / "targets.jsonl"))
    arms = {name: by_id(report["picture_open_rows"][name]) for name in ("normal", "none")}
    if targets.keys() != inputs.keys() or any(arm.keys() != inputs.keys() for arm in arms.values()):
        raise ValueError("held dump must contain both readings of every exact held row")
    cases = []
    assets = {}
    for row_id, row in inputs.items():
        target = targets[row_id]
        photo = lookup[row["image_sha256"]]
        source = repo / "candidates" / photo["dir"] / "data"
        photo_id = photo["id"]
        if photo_id not in assets:
            assets[photo_id] = {
                "size": photo["size"],
                "rgb": image_bytes(source / photo["image"], photo["image_sha256"], photo["size"], "RGB"),
                "masks": {
                    mask["id"]: image_bytes(source / mask["mask"], mask["sha256"], photo["size"], "L")
                    for mask in photo["targets"]
                },
            }
        for arm in arms.values():
            frame = arm[row_id]["image_frame"]
            if (frame["sha256"] != photo["image_sha256"] or frame["size"] != photo["size"]
                    or frame["source_anchor"] != row["anchor"]):
                raise ValueError(f"Native photo or anchor mismatch: {row_id}")
        cases.append({
            "id": row_id, "photo_id": photo_id, "group": target["pair_group"],
            "language": row["language"], "target_id": target["mask_id"], "anchor": row["anchor"],
            "normal": arms["normal"][row_id]["text"], "none": arms["none"][row_id]["text"],
        })
    result = subprocess.run(["node", str(here / "score-native-point-outlines.mjs")],
                            input=json.dumps({"cases": cases, "assets": assets}), text=True,
                            capture_output=True, check=True)
    scores = json.loads(result.stdout)
    scores["native_report_sha256"] = hashlib.sha256(args.native_result.read_bytes()).hexdigest()
    scores["held_identity"] = identity
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(scores, out, indent=2, sort_keys=True)
        out.write("\n")


if __name__ == "__main__":
    main()
