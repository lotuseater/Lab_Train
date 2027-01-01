"""Validate release structure, independent annotation checks and exact edit locality."""
import argparse
from collections import Counter, defaultdict
import io
from itertools import combinations
import json
from pathlib import Path

from PIL import Image

from build import digest, estimate_hash, image_bytes, outline, require


def read(root, path):
    return [json.loads(line) for line in (root / path).read_text().splitlines()]


def checked(path, sha):
    data = path.read_bytes()
    require(digest(data) == sha, f"checksum mismatch {path}")
    return data


def minimum_distance(pairs):
    return min((a ^ b).bit_count() for a, b in pairs)


def points_in_box(mask, row, seg):
    x_names = ("BoxXMin", "BoxXMax") if seg else ("XMin", "XMax")
    y_names = ("BoxYMin", "BoxYMax") if seg else ("YMin", "YMax")
    x0, x1 = [float(row[k]) for k in x_names]
    y0, y1 = [float(row[k]) for k in y_names]
    width, height = mask.size
    dx = 3 / width
    dy = 3 / height
    pixels = mask.load()
    result = 0
    for y in range(height):
        if y0-dy <= (y+.5)/height <= y1+dy:
            result += sum(bool(pixels[x,y]) for x in range(width)
                          if x0-dx <= (x+.5)/width <= x1+dx)
    return result


def verify_polygon(points, size):
    width, height = size
    require(len(points) == len({tuple(p) for p in points}) >= 3
            and all(0 <= x < width and 0 <= y < height for x,y in points), "invalid polygon vertices")
    edges = list(zip(points, points[1:] + points[:1]))

    def turn(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    for i, (a,b) in enumerate(edges):
        for j, (c,d) in enumerate(edges[i+2:], start=i+2):
            if i == 0 and j == len(edges)-1:
                continue
            ranges_meet = all(max(min(a[k],b[k]), min(c[k],d[k])) <= min(max(a[k],b[k]),max(c[k],d[k]))
                              for k in (0,1))
            require(not (ranges_meet and turn(a,b,c)*turn(a,b,d) <= 0 and turn(c,d,a)*turn(c,d,b) <= 0),
                    "self-intersecting polygon")

def checked_render(photo, mask):
    # Compare the renderer with a scalar policy after the edited PNG is encoded
    # and decoded. A missing neighbor at the image boundary counts as exterior.
    src = photo.load()
    fg = mask.load()
    encoded = image_bytes(outline(photo, mask))
    result = Image.open(io.BytesIO(encoded)).convert("RGB").load()
    outside = strip = changed = 0
    width, height = photo.size
    for y in range(height):
        for x in range(width):
            boundary = False
            if fg[x, y]:
                boundary = (x < 2 or x >= width-2 or y < 2 or y >= height-2 or
                            any(not fg[i, j] for j in range(y-2, y+3) for i in range(x-2, x+3)))
            actual = result[x,y]
            if boundary:
                require(actual == (255, 40, 183), "wrong inward stroke pixel")
                strip += 1
            else:
                require(actual == src[x,y], "pixel outside edit was changed")
                outside += 1
            changed += actual != src[x,y]
    require(strip > 0 and changed > 0, "empty stroke")
    return digest(encoded), outside, strip, changed


def verify(root, old_dir, render_dir):
    manifest = json.loads((root / "MANIFEST.json").read_text())
    for name, sha in manifest["records_sha256"].items():
        checked(root / name, sha)
    photos = read(root, "sources.jsonl")
    manual = read(root, "review.jsonl")
    require({p["photo_id"] for p in manual} == {p["photo_id"] for p in photos}, "missing photo review")
    decoded = {}
    for field in ("photo_id", "scene_family", "source_group", "archive_jpeg_sha256", "image_sha256"):
        require(len({p[field] for p in photos}) == len(photos), f"duplicate {field}")
    for key in ("creator_profile", "flickr_photo_id"):
        require(len({p["source_rights"][key] for p in photos}) == len(photos), f"duplicate {key}")
    hashes = defaultdict(list)
    for p in photos:
        img = Image.open(io.BytesIO(checked(root / p["image"], p["image_sha256"])))
        require(img.mode == "RGB" and list(img.size) == p["size"] and max(img.size) == 448, "photo shape")
        require(p["source_rights"]["license"] == "https://creativecommons.org/licenses/by/2.0/"
                and p["flickr_mirror_dhash_distance"] <= 5, "unverified source")
        value = estimate_hash(img)
        require(value == int(p["image_dhash64"], 16), "photo perceptual hash mismatch")
        hashes[p["split"]].append(value)
        decoded[p["photo_id"]] = (p, img)
    all_hashes = hashes["train"] + hashes["held"]
    old_hashes = [estimate_hash(Image.open(f)) for f in sorted(old_dir.glob("*.jpg"))]
    require(len(old_hashes) == 16, "expected the 16 published previous pilot images")
    nearest = minimum_distance((a,b) for a in hashes["train"] for b in hashes["held"])
    nearest_old = minimum_distance((a,b) for a in all_hashes for b in old_hashes)
    require(nearest >= 10 and nearest_old >= 10 and minimum_distance(combinations(all_hashes,2)) >= 10,
            "possible visual near duplicate")
    stats = Counter()
    bbox_fraction = []
    pair_examples = defaultdict(set)
    if render_dir:
        render_dir.mkdir(parents=True, exist_ok=True)
    for split in ("train", "held"):
        target_records = read(root, f"{split}/targets.jsonl")
        targets = {r["target_id"]: r for r in target_records}
        keys = read(root, f"{split}/key.jsonl")
        inputs = read(root, f"{split}/input.jsonl")
        require(len(keys) == len(inputs) == len({r["id"] for r in keys}), "duplicate or missing key")
        require(len(target_records) == len(targets), "duplicate target")
        for inp, key in zip(inputs, keys, strict=True):
            photo = decoded[key["photo_id"]][0]
            require(inp["id"] == key["id"] and inp["image"] == photo["image"] and split == photo["split"]
                    and key["group_id"] == photo["source_group"] and set(inp) == {"id","image","prompt"},
                    "input/key alignment or leakage")
            positive = key["status"] == "outlined"
            require((positive and key["target_id"] in targets and
                     targets[key["target_id"]]["photo_id"] == key["photo_id"]) or
                    (key["status"] in {"target_absent","ambiguous_target"} and key["target_id"] is None),
                    "invalid status or target")
            stats[f"{split}/{key['language']}/{key['status']}"] += 1
            if positive:
                stats[f"{split}/{targets[key['target_id']]['category']}/positive_rows"] += 1
            pair_examples[(split, key["language"], inp["prompt"])].add(key["status"])
        for target in targets.values():
            img = decoded[target["photo_id"]][1]
            mask = Image.open(io.BytesIO(checked(root / target["mask"], target["mask_sha256"])))
            hist = mask.histogram()
            require(mask.mode == "L" and mask.size == img.size and sum(hist[1:255]) == 0
                    and 50 < hist[255] < mask.width * mask.height * .75, "invalid mask")
            masked = target["annotation"] == "open-images-instance-mask"
            if not masked:
                verify_polygon(target["points"], mask.size)
            support = target["upstream"] if masked else target["independent_bbox_annotation"]
            fraction = points_in_box(mask, support, masked) / hist[255]
            require(fraction >= .94, (target["target_id"], "independent box support", fraction))
            bbox_fraction.append(fraction)
            for x, y, expected in target.get("review_points", []):
                require(bool(mask.getpixel((x,y))) == bool(expected), f"visual landmark mismatch {target['target_id']}")
            sha, outside, strip, changed = checked_render(img, mask)
            require(sha == target["outline_png_sha256"], "edited PNG digest mismatch")
            if render_dir:
                (render_dir / f"{target['target_id']}.png").write_bytes(image_bytes(outline(img, mask)))
            stats["tested_target_masks"] += 1
            stats["identical_pixels_outside_stroke"] += outside
            stats["stroke_pixels"] += strip
            stats["changed_pixels_inside_stroke"] += changed
    for split in ("train","held"):
        for lang in ("en","uk"):
            require(any(k[:2] == (split,lang) and {"outlined","target_absent"} <= v for k,v in pair_examples.items()),
                    "missing exact-text positive/absence photo controls")
    stats.update({"minimum_train_held_dhash_distance": nearest,
                  "minimum_distance_to_previous_pilot": nearest_old,
                  "minimum_independent_box_foreground_fraction": min(bbox_fraction)})
    return dict(stats)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("previous_pilot_images", type=Path)
    cli.add_argument("--render-dir", type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.release,args.previous_pilot_images,args.render_dir),indent=2,sort_keys=True))
