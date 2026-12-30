"""Generate original document lookup cards with reciprocal value swaps."""
import argparse
import hashlib
import io
from itertools import combinations
import json
from pathlib import Path
import random
import zipfile

from PIL import Image, ImageDraw, ImageFont

LABELS = ("AMBER", "INDIGO")
FONT = Path("/usr/share/fonts/truetype/dejavu")


def render(held, ordered, values):
    image = Image.new("RGB", (224, 224), "#fffdf8" if held else "#f3f8ff")
    draw = ImageDraw.Draw(image)
    face = FONT / ("DejaVuSerif-Bold.ttf" if held else "DejaVuSans-Bold.ttf")
    header = ImageFont.truetype(str(face), 20)
    body = ImageFont.truetype(str(face), 25)
    draw.text((112, 36), "LIBRARY STOCK" if held else "STOCK CARD", fill="#151515",
              font=header, anchor="mm")
    for y, key in zip((96, 155), ordered, strict=True):
        text = f"{key}  {values[key]}"
        if held:
            draw.text((112, y), text, fill="#151515", font=body, anchor="mm")
        else:
            draw.text((18, y), text, fill="#151515", font=body, anchor="lm")
    buf = io.BytesIO()
    image.save(buf, format="PNG", compress_level=9)
    return buf.getvalue()


def build(output):
    files = {}
    for split, count in (("train", 32), ("held", 12)):
        held = split == "held"
        rows = []
        domain = range(60, 96) if held else range(12, 58)
        distinct = random.Random(11566 + held).sample(list(combinations(domain, 2)), count)
        for world, (a, b) in enumerate(distinct):
            rng = random.Random(11566_000 + world + (1000 if held else 0))
            # The train/held value-pair domains are also disjoint.
            order = list(LABELS)
            rng.shuffle(order)
            target = rng.choice(LABELS)
            group = f"doc-{split}-{world:03}"
            for side, values in enumerate((dict(zip(LABELS, (a, b))), dict(zip(LABELS, (b, a))))):
                media = render(held, order, values)
                stem = hashlib.sha256(media).hexdigest()
                path = f"images/{stem}.png"
                files[f"{split}/{path}"] = media
                for lang in ("en", "uk"):
                    for task in ("lookup", "total"):
                        question = {
                            ("en", "lookup"): f"How many items are listed for {target}? Give the number only.",
                            ("uk", "lookup"): f"Скільки одиниць зазначено для {target}? Наведіть лише число.",
                            ("en", "total"): "How many items are listed in total? Give the number only.",
                            ("uk", "total"): "Скільки одиниць зазначено разом? Наведіть лише число.",
                        }[lang, task]
                        rows.append({
                            "id": f"{group}/{task}/{lang}/{side}", "group_id": group,
                            "pair_id": f"{group}/{task}/{lang}", "language": lang, "split": split,
                            "task": task, "target": target if task == "lookup" else None,
                            "question": question, "image": path,
                            "answer": str(values[target] if task == "lookup" else sum(values.values())),
                        })
        files[f"{split}/rows.jsonl"] = "".join(
            json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows
        ).encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, blob in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 30, 0, 0, 0))
            archive.writestr(entry, blob, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    manifest = {"license": "CC0-1.0", "status": "local diagnostic candidate",
                "archive_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                "train_worlds": 32, "held_worlds": 12,
                "font_sha256": {name: hashlib.sha256((FONT / name).read_bytes()).hexdigest()
                                for name in ("DejaVuSerif-Bold.ttf", "DejaVuSans-Bold.ttf")},
                "files": {name: hashlib.sha256(blob).hexdigest() for name, blob in sorted(files.items())}}
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data/document-number-lookup.zip")
    build(cli.parse_args().out)
