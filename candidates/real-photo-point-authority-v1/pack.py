#!/usr/bin/env python3
"""Pack point-authoritative photo masks with separate model inputs and labels."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter


GRID = 24
PROMPTS = {
    "en": "Outline the foreground object at the supplied point. Return JSON with status outlined and runs for a 24 by 24 mask over the entire photo, or status target_absent if the point is on background. Runs alternate background and foreground in row-major order, starting with background.",
    "uk": "Обведи об’єкт переднього плану у вказаній точці. Поверни JSON зі status outlined і runs для маски 24 на 24 на всьому фото, або status target_absent, якщо точка на тлі. Runs чергують тло й об’єкт по рядках, починаючи з тла.",
}
PARTITIONS = ("train", "held")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def checked_path(repo, photo, field, expected, kind):
    relative = Path(field)
    if relative.parent != Path(photo["split"], kind) or relative.suffix != ".png":
        raise ValueError(f"Invalid asset path: {field}")
    if photo["dir"] not in {"real-photo-referents-v1", "real-photo-referents-v2"}:
        raise ValueError("Unknown parent bank")
    path = repo / "candidates" / photo["dir"] / "data" / relative
    if digest(path) != expected:
        raise ValueError(f"Asset digest mismatch: {path}")
    with Image.open(path) as image:
        if list(image.size) != photo["size"] or image.format != "PNG":
            raise ValueError(f"Invalid asset shape or format: {path}")
    return path


def pixel(point, size):
    return tuple(round(coord * (axis - 1) / 1000) for coord, axis in zip(point, size, strict=True))


def normalized(point, size):
    return [round(coord * 1000 / (axis - 1)) for coord, axis in zip(point, size, strict=True)]


def point_on(mask, others, supplied):
    exclusive = ImageChops.subtract(mask, others)
    if supplied is not None and exclusive.getpixel(pixel(supplied, mask.size)):
        return supplied, "parent_reviewed"
    for diameter in (17, 9, 5, 3):
        interior = exclusive.filter(ImageFilter.MinFilter(diameter))
        bounds = interior.getbbox()
        if bounds is None:
            continue
        left, top, right, bottom = bounds
        mid_x, mid_y = (left + right - 1) / 2, (top + bottom - 1) / 2
        x, y = min(
            ((x, y) for y in range(top, bottom) for x in range(left, right)
             if interior.getpixel((x, y))
             and diameter // 2 <= x < mask.width - diameter // 2
             and diameter // 2 <= y < mask.height - diameter // 2),
            key=lambda point: (point[0] - mid_x) ** 2 + (point[1] - mid_y) ** 2,
            default=(None, None),
        )
        if x is not None:
            point = normalized((x, y), mask.size)
            if not exclusive.getpixel(pixel(point, mask.size)):
                raise ValueError("Derived anchor rounding moved off the exclusive mask")
            return point, "exclusive_mask_interior"
    raise ValueError("No exclusive instance interior for anchor")


def encode(mask):
    grid = mask.resize((GRID, GRID), Image.Resampling.BOX).point(
        lambda value: 255 if value >= 128 else 0
    )
    values = list(grid.get_flattened_data())
    if not any(values):
        raise ValueError("24 by 24 codec erased the instance")
    runs = [0]
    previous = 0
    for value in values:
        if value != previous:
            runs.append(0)
            previous = value
        runs[-1] += 1
    decoded = Image.new("L", (GRID, GRID))
    decoded.putdata([255 * (index % 2) for index, count in enumerate(runs) for _ in range(count)])
    if decoded.tobytes() != grid.tobytes() or sum(runs) != GRID * GRID:
        raise ValueError("Mask codec round trip mismatch")
    restored = decoded.resize(mask.size, Image.Resampling.NEAREST)
    overlap = ImageChops.darker(mask, restored).histogram()[255]
    union = ImageChops.lighter(mask, restored).histogram()[255]
    return runs, overlap / union, restored


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                            for row in rows), encoding="utf-8")


def pack(repo, manifest, out):
    stats = {split: Counter() for split in PARTITIONS}
    examples = {split: [] for split in PARTITIONS}
    keys = {split: [] for split in PARTITIONS}
    fidelity = {split: [] for split in PARTITIONS}
    identities = {split: set() for split in PARTITIONS}
    seen = set()
    for photo in manifest["photos"]:
        split, photo_id = photo["split"], photo["id"]
        if photo_id in seen:
            raise ValueError(f"Repeated photo: {photo_id}")
        seen.add(photo_id)
        for field in ("group", "creator", "flickr_id", "image_sha256"):
            if not photo[field]:
                raise ValueError(f"Missing {field}: {photo_id}")
            identities[split].add((field, photo[field]))
        source = checked_path(repo, photo, photo["image"], photo["image_sha256"], "images")
        masks = {}
        for target in photo["targets"]:
            path = checked_path(repo, photo, target["mask"], target["sha256"], "masks")
            with Image.open(path) as image:
                masks[target["id"]] = image.convert("L").point(lambda value: 255 if value else 0)
        if len(masks) < 2 or len(masks) != len(photo["targets"]):
            raise ValueError(f"Needs distinct mask IDs: {photo_id}")
        union = Image.new("L", tuple(photo["size"]))
        for mask in masks.values():
            union = ImageChops.lighter(union, mask)

        variants = []
        for target in photo["targets"]:
            target_id = target["id"]
            others = Image.new("L", union.size)
            for other_id, other in masks.items():
                if other_id != target_id:
                    others = ImageChops.lighter(others, other)
            point, origin = point_on(masks[target_id], others, target["point"])
            runs, iou, restored = encode(masks[target_id])
            stats[split][origin] += 1
            stats[split]["codec_anchor_hits"] += int(bool(restored.getpixel(pixel(point, union.size))))
            fidelity[split].append(iou)
            variants.append((point, {"status": "outlined", "runs": runs}, target_id))
        if len({tuple(answer["runs"]) for _, answer, _ in variants}) != len(variants):
            raise ValueError(f"Distinct instances collapse to the same compact mask: {photo_id}")
        if "background" in photo:
            x, y, surface = photo["background"]
            if not surface or not 8 <= x < union.width - 8 or not 8 <= y < union.height - 8:
                raise ValueError(f"Invalid reviewed background point: {photo_id}")
            point = normalized((x, y), union.size)
            if union.crop((x - 8, y - 8, x + 9, y + 9)).getbbox() or pixel(point, union.size) != (x, y):
                raise ValueError(f"Background point too close to a labeled instance: {photo_id}")
            variants.append((point, {"status": "target_absent"}, None))
            stats[split]["backgrounds"] += 1
        if len({tuple(point) for point, _, _ in variants}) != len(variants):
            raise ValueError(f"Repeated anchor: {photo_id}")
        stats[split]["photos"] += 1
        stats[split]["masks"] += len(masks)
        stats[split]["positive_pairs_per_language"] += sum(1 for _ in combinations(masks, 2))
        for language, prompt in PROMPTS.items():
            for index, (point, answer, target_id) in enumerate(variants):
                row_id = f"{photo_id}-{language}-{index}"
                examples[split].append({
                    "id": row_id, "image": source.relative_to(repo).as_posix(),
                    "image_sha256": photo["image_sha256"], "size": photo["size"],
                    "prompt": prompt, "anchor": point, "language": language,
                })
                keys[split].append({
                    "id": row_id, "answer": answer, "mask_id": target_id,
                    "pair_group": f"{photo_id}-{language}",
                })
    overlap = identities["train"] & identities["held"]
    if overlap:
        raise ValueError(f"Cross-split source, creator or image overlap: {overlap}")

    report = {}
    for split in PARTITIONS:
        destination = out / split
        destination.mkdir(parents=True, exist_ok=True)
        input_path, labels_path = destination / "inputs.jsonl", destination / "targets.jsonl"
        write_jsonl(input_path, examples[split])
        write_jsonl(labels_path, keys[split])
        report[split] = {
            **stats[split], "rows": len(examples[split]),
            "codec_iou_mean": round(sum(fidelity[split]) / len(fidelity[split]), 4),
            "codec_iou_min": round(min(fidelity[split]), 4),
            "inputs_sha256": digest(input_path), "targets_sha256": digest(labels_path),
        }
    (out / "audit.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    script = Path(__file__).resolve()
    manifest = json.loads(script.with_name("sources.json").read_text(encoding="utf-8"))
    print(json.dumps(pack(script.parents[2], manifest, args.out), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
