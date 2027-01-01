#!/usr/bin/env python3
"""Score an exact Native held dump at the packaged photo resolution."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zlib

from PIL import Image, ImageChops, ImageFilter, ImageOps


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


def render_edits(directory, jobs, photos, cases):
    """Render an inward 3-pixel stroke and compare pixels after PNG readback."""
    if directory.exists():
        raise FileExistsError(directory)
    directory.mkdir()
    receipts = {}
    for job in jobs:
        row_id = job["id"]
        if not re.fullmatch(r"[a-z0-9-]+", row_id) or row_id in receipts or cases[row_id] != job["photo_id"]:
            raise ValueError(f"unexpected outline edit identity: {row_id}")
        photo = photos[job["photo_id"]]
        size = tuple(photo["size"])
        total = size[0] * size[1]
        original = Image.frombytes("RGB", size, base64.b64decode(photo["rgb"], validate=True))
        receipts[row_id] = {}
        for arm in ("raw", "refined"):
            decoder = zlib.decompressobj(-zlib.MAX_WBITS)
            bits = decoder.decompress(base64.b64decode(job[arm], validate=True), total + 1)
            if len(bits) != total or not decoder.eof or decoder.unused_data or set(bits) - {0, 1}:
                raise ValueError(f"invalid outline mask for {row_id}/{arm}")
            mask = Image.frombytes("L", size, bits).point(lambda value: value * 255)
            inset = ImageOps.expand(mask, border=3, fill=0).filter(ImageFilter.MinFilter(7))
            stroke = ImageChops.subtract(mask, inset.crop((3, 3, size[0]+3, size[1]+3)))
            if not stroke.getbbox():
                raise ValueError(f"empty outline stroke for {row_id}/{arm}")
            color = Image.new("RGB", size, (255, 40, 183))
            path = directory / f"{row_id}-{arm}.png"
            with path.open("xb") as output:
                Image.composite(color, original, stroke).save(output, format="PNG")
            with Image.open(path) as output:
                rendered = output.convert("RGB")
                outside = ImageChops.multiply(ImageChops.difference(rendered, original),
                                               ImageOps.invert(stroke).convert("RGB"))
                inside = ImageChops.multiply(ImageChops.difference(rendered, color), stroke.convert("RGB"))
                if outside.getbbox() or inside.getbbox():
                    raise RuntimeError(f"stroke edit changed unexpected pixels for {row_id}/{arm}")
            stroke_pixels = stroke.histogram()[255]
            receipts[row_id][arm] = {
                "file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "source_image_sha256": photo["sha256"], "stroke_pixels": stroke_pixels,
                "protected_pixels": total - stroke_pixels,
            }
    return receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-result", required=True, type=Path)
    parser.add_argument("--held", required=True, type=Path, help="pack.py's held directory")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--edits-dir", type=Path, help="save optional raw and refined outline PNGs in a new directory")
    parser.add_argument("--adaptive-refiner", type=Path, help="local compiled adaptive-mask executable")
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    here = Path(__file__).resolve().parent
    repo = here.parents[1]
    report = json.loads(args.native_result.read_text())
    identity = report["picture_stream"]["open_identity"]
    present_manifest = args.held.parent / "MANIFEST.json"
    grid = identity.get("grid", 24)
    if type(grid) is not int or grid not in (24, 48, 64):
        raise ValueError("unsupported Native mask grid")
    if identity.get("format", "rle-row-major-background-first-v1") != "rle-row-major-background-first-v1":
        raise ValueError("unsupported Native mask format")
    manifest = {}
    if present_manifest.is_file():
        manifest_bytes = present_manifest.read_bytes()
        if hashlib.sha256(manifest_bytes).hexdigest() != identity.get("manifest_sha256"):
            raise ValueError("Native grid manifest digest mismatch")
        manifest = json.loads(manifest_bytes)
        if manifest["grid_size"] != grid or manifest["format"] != f"point-authority-{grid}-rle-v1":
            raise ValueError("Native grid disagrees with the pinned input pack")
        data = present_manifest.parent
        verified = {}
        for name in ("sources.jsonl", "held/masks.jsonl"):
            path = data / name
            payload = path.read_bytes()
            if hashlib.sha256(payload).hexdigest() != manifest["files"][name]:
                raise ValueError(f"pinned metadata digest mismatch: {name}")
            verified[name] = [json.loads(line) for line in payload.splitlines()]
        masks_by_photo = {}
        for row in verified["held/masks.jsonl"]:
            if row["mask_sha256"] != manifest["files"][row["mask"]]:
                raise ValueError(f"mask hash differs from manifest: {row['mask']}")
            masks_by_photo.setdefault(row["photo_id"], []).append({
                "id": row["target_id"], "mask": row["mask"], "sha256": row["mask_sha256"],
            })
        lookup = {}
        for row in verified["sources.jsonl"]:
            if row["split"] != "held":
                continue
            if row["image_sha256"] != manifest["files"][row["image"]]:
                raise ValueError(f"image hash differs from manifest: {row['image']}")
            lookup[row["image"]] = {
                **row, "id": row["photo_id"], "targets": masks_by_photo.pop(row["photo_id"]),
            }
        if masks_by_photo:
            raise ValueError("pinned masks without source photos")
    else:
        if grid != 24 or identity.get("manifest_sha256"):
            raise ValueError("a different mask grid requires a verified pack manifest")
        bank = repo / "candidates/real-photo-point-authority-v1"
        photos = json.loads((bank / "sources.json").read_text())["photos"]
        lookup = {row["image_sha256"]: row for row in photos if row["split"] == "held"}
    for name, field in (("inputs.jsonl", "held_inputs_sha256"), ("targets.jsonl", "held_targets_sha256")):
        digest = hashlib.sha256((args.held / name).read_bytes()).hexdigest()
        if digest != identity[field] or (manifest and digest != manifest["files"]["held/" + name]):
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
        photo = lookup[row["image"] if manifest else row["image_sha256"]]
        source = data if manifest else repo / "candidates" / photo["dir"] / "data"
        photo_id = photo["id"]
        if photo_id not in assets:
            assets[photo_id] = {
                "size": photo["size"], "sha256": photo["image_sha256"],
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
            "language": target["language"] if manifest else row["language"],
            "target_id": target["target_id"] if manifest else target["mask_id"], "anchor": row["anchor"],
            "normal": arms["normal"][row_id]["text"], "none": arms["none"][row_id]["text"],
            "normal_stop": arms["normal"][row_id]["stop"], "none_stop": arms["none"][row_id]["stop"],
        })
    command = ["node", str(here / "score-native-point-outlines.mjs")]
    if args.adaptive_refiner:
        command.append(str(args.adaptive_refiner.resolve(strict=True)))
    result = subprocess.run(command,
                            input=json.dumps({"cases": cases, "assets": assets, "grid": grid,
                                              "exportEdits": args.edits_dir is not None}), text=True,
                            capture_output=True, check=True)
    scores = json.loads(result.stdout)
    scores["native_report_sha256"] = hashlib.sha256(args.native_result.read_bytes()).hexdigest()
    scores["held_identity"] = identity
    if args.edits_dir is not None:
        jobs = scores.pop("edits")
        eligible = {row["id"]: row["photo_id"] for row in scores["rows"] if row["raw"]["anchorHit"]}
        if {job["id"]: job["photo_id"] for job in jobs} != eligible or len(jobs) != len(eligible):
            raise RuntimeError("the PNG inputs do not match the scored outline rows")
        scores["edits"] = render_edits(args.edits_dir, jobs, assets, eligible)
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(scores, out, indent=2, sort_keys=True)
        out.write("\n")


if __name__ == "__main__":
    main()
