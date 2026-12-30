"""Derive replay-compatible JSONL from the pinned original outdoor-scene candidate."""
import argparse
import json
from pathlib import Path
import unicodedata
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
with zipfile.ZipFile(args.archive) as archive:
    for split in ("train", "held"):
        rows = []
        for line in archive.read(f"{split}/rows.jsonl").splitlines():
            original = json.loads(line)
            if original["task"] != "draw_scene":
                continue
            if "input_image" in original or original["response_type"] != "image" or original["split"] != split:
                raise ValueError(original["id"])
            target = archive.read(f'{split}/{original["target_image"]}').decode("utf-8").strip()
            if not (target.startswith("<svg ") and target.endswith("</svg>")):
                raise ValueError(original["id"])
            suffix = ("Поверніть повне зображення у форматі SVG." if original["language"] == "uk"
                      else "Return a complete SVG image.")
            rows.append(dict(id=original["id"], group_id=original["family"], language=original["language"],
                             topic="draw-outdoor-scene",
                             prompt=unicodedata.normalize("NFC", original["prompt"]) + "\n" + suffix,
                             response=target))
        expected = 96 if split == "train" else 48
        if len(rows) != expected or len({row["id"] for row in rows}) != expected:
            raise ValueError(f"unexpected rows in {split}")
        with (args.output / f"{split}.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
