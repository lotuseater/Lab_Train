"""Original geometric length contrasts. Verify labels from decoded PNG pixels."""
import argparse
from collections import defaultdict
import hashlib
import io
import itertools
import json
from pathlib import Path
import random
import zipfile

from PIL import Image, ImageDraw

RED, BLUE = (186, 33, 48), (28, 82, 182)


def image(held, lengths, reverse, origin):
    png = Image.new("RGB", (224, 224), "#f5f4ec" if held else "white")
    draw = ImageDraw.Draw(png)
    for j, (color, length) in enumerate(zip((RED, BLUE), lengths, strict=True)):
        y = (146, 70)[j] if reverse else (70, 146)[j]
        x = origin[j]
        draw.rectangle((x, y - 3, x + length - 1, y + 3), fill=color)
    if held:
        png = png.transpose(Image.Transpose.ROTATE_90)
    out = io.BytesIO()
    png.save(out, format="PNG", compress_level=9)
    return out.getvalue()


def build(directory):
    directory.mkdir(parents=True, exist_ok=True)
    files = {}
    for split, count in (("train", 24), ("held", 12)):
        held = split == "held"
        rng = random.Random(11600 + held)
        sizes = list(range(82, 142, 6)) if held else list(range(42, 120, 6))
        shapes = rng.sample(list(itertools.combinations(sizes, 2)), count * 2 // 3)
        rows = []
        for world in range(count):
            equality = world % 3 == 0
            a, b = (sizes[world % len(sizes)],) * 2 if equality else shapes.pop()
            group = f"segment-{split}-{world:02}"
            for side in (0, 1):
                lengths = (a, b) if side == 0 else (b, a)
                # Equal-length pairs change layout only; unequal pairs change the answer.
                reverse = bool(world % 2) ^ bool(side and equality)
                blob = image(held, lengths, reverse, (17 + world, 56 - world))
                path = f'images/{hashlib.sha256(blob).hexdigest()}.png'
                files[f"{split}/{path}"] = blob
                for lang, question in (
                    ("en", "Which segment is longer? Answer red, blue, or equal."),
                    ("uk", "Який відрізок довший? Відповідайте: червоний, синій або однакові."),
                ):
                    answer = ("equal" if a == b else "red" if lengths[0] > lengths[1] else "blue")
                    translated = {"red": "червоний", "blue": "синій", "equal": "однакові"}
                    rows.append({"id": f"{group}/{lang}/{side}", "group_id": group,
                                 "pair_id": f"{group}/{lang}", "split": split, "language": lang,
                                 "image": path, "question": question,
                                 "answer": answer if lang == "en" else translated[answer]})
        files[f"{split}/rows.jsonl"] = "".join(
            json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows
        ).encode()
    archive = directory / "segments.zip"
    with zipfile.ZipFile(archive, "w") as output:
        for name, blob in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 30, 0, 0, 0))
            output.writestr(entry, blob, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    manifest = {"license": "CC0-1.0", "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                "files": {name: hashlib.sha256(blob).hexdigest() for name, blob in sorted(files.items())}}
    (directory / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")


def measure(blob):
    with Image.open(io.BytesIO(blob)) as image:
        assert image.size == (224, 224) and image.mode == "RGB"
        red, blue = [], []
        for index, (r, g, b) in enumerate(zip(*[iter(image.tobytes())] * 3, strict=True)):
            if r > 120 and r > 2 * g and r > 2 * b:
                red.append(divmod(index, 224))
            if b > 120 and b > 2 * r and b > 1.5 * g:
                blue.append(divmod(index, 224))
        bounds = []
        for points in (red, blue):
            ys, xs = zip(*points, strict=True)
            dy, dx = max(ys) - min(ys) + 1, max(xs) - min(xs) + 1
            assert min(dy, dx) == 7 and dy * dx == len(points)
            bounds.append(max(dy, dx))
        return tuple(bounds), hashlib.sha256(image.tobytes()).hexdigest()


def verify(directory):
    manifest = json.loads((directory / "MANIFEST.json").read_bytes())
    archive = directory / "segments.zip"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == manifest["archive_sha256"]
    previous, all_shapes, report = set(), set(), {}
    with zipfile.ZipFile(archive) as source:
        assert set(source.namelist()) == set(manifest["files"])
        for name, sha in manifest["files"].items():
            assert hashlib.sha256(source.read(name)).hexdigest() == sha
        for split, expected in (("train", 24), ("held", 12)):
            rows = list(map(json.loads, source.read(f"{split}/rows.jsonl").splitlines()))
            paths = {r["image"] for r in rows}
            assert len(paths) == 2 * expected and len(rows) == len({r["id"] for r in rows}) == 4 * expected
            decoded = {p: measure(source.read(f"{split}/{p}")) for p in paths}
            hashes = {h for _, h in decoded.values()}
            assert not hashes & previous
            previous |= hashes
            pairs = defaultdict(list)
            for row in rows:
                assert row["split"] == split and row["group_id"].startswith(f"segment-{split}-")
                (red, blue), _ = decoded[row["image"]]
                rank = (red > blue) - (red < blue)
                options = ("equal", "red", "blue") if row["language"] == "en" else (
                    "однакові", "червоний", "синій")
                assert row["answer"] == options[rank]
                pairs[row["pair_id"]].append(row)
            equalities, shapes = 0, set()
            for a, b in pairs.values():
                assert a["question"] == b["question"] and a["image"] != b["image"]
                dimensions = decoded[a["image"]][0]
                assert dimensions == decoded[b["image"]][0][::-1]
                equal = dimensions[0] == dimensions[1]
                assert (a["answer"] == b["answer"]) == equal
                equalities += equal
                shapes.add(tuple(sorted(dimensions)))
            assert not shapes & all_shapes
            all_shapes |= shapes
            report[split] = {"rows": len(rows), "worlds": expected, "pngs": len(paths),
                             "changed_pairs": len(pairs) - equalities, "equal_pairs": equalities}
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=Path(__file__).resolve().parent / "data")
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.data)
    print(json.dumps(verify(args.data), indent=2, sort_keys=True))
