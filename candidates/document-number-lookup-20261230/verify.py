"""Read each actual document image with independent OCR and verify the QA pairs."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

from PIL import Image


def read_pixels(image_bytes):
    with Image.open(io.BytesIO(image_bytes)) as png:
        if png.size != (224, 224) or png.mode != "RGB":
            raise ValueError("invalid source image format")
        pixels = hashlib.sha256(png.tobytes()).hexdigest()
    result = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "6"],
                            input=image_bytes, capture_output=True, check=True)
    found = re.findall(r"^(AMBER|INDIGO)\s+([0-9]+)$", result.stdout.decode().strip(), re.MULTILINE)
    if len(found) != 2 or {x[0] for x in found} != {"AMBER", "INDIGO"}:
        raise ValueError(f"OCR could not read both rows: {result.stdout!r}")
    return dict((label, int(count)) for label, count in found), pixels


def verify(root):
    path = root / "document-number-lookup.zip"
    manifest = json.loads(path.with_suffix(".manifest.json").read_bytes())
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["archive_sha256"]:
        raise ValueError("wrong archive digest")
    reports, split_pixels, split_values = {}, {}, {}
    with zipfile.ZipFile(path) as archive:
        assert set(archive.namelist()) == set(manifest["files"])
        for name, expected in manifest["files"].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == expected
        for split, worlds in (("train", 32), ("held", 12)):
            rows = list(map(json.loads, archive.read(f"{split}/rows.jsonl").splitlines()))
            paths = sorted({row["image"] for row in rows})
            with ThreadPoolExecutor(max_workers=4) as pool:
                texts = pool.map(read_pixels, [archive.read(f"{split}/{p}") for p in paths])
                parsed = dict(zip(paths, texts, strict=True))
            pairs, groups = defaultdict(list), set()
            assert len({row["id"] for row in rows}) == len(rows) == worlds * 8
            assert len(paths) == worlds * 2
            for row in rows:
                assert row["split"] == split and row["group_id"].startswith(f"doc-{split}-")
                counts, _ = parsed[row["image"]]
                if row["task"] == "lookup":
                    assert row["target"] in row["question"]
                    answer = counts[row["target"]]
                elif row["task"] == "total":
                    answer = sum(counts.values())
                else:
                    raise ValueError("unknown document task")
                assert str(answer) == row["answer"], row["id"]
                assert not re.search(r"[0-9]", row["question"])
                pairs[row["pair_id"]].append(row)
                groups.add(row["group_id"])
            assert len(groups) == worlds
            for left, right in pairs.values():
                assert left["question"] == right["question"] and left["image"] != right["image"]
                assert (left["answer"] != right["answer"]) == (left["task"] == "lookup")
                a, b = (parsed[row["image"]][0] for row in (left, right))
                assert (a["AMBER"], a["INDIGO"]) == (b["INDIGO"], b["AMBER"])
            split_pixels[split] = {pixels for _, pixels in parsed.values()}
            split_values[split] = {v for counts, _ in parsed.values() for v in counts.values()}
            assert len(split_pixels[split]) == worlds * 2
            reports[split] = {"worlds": worlds, "verified_pngs": len(paths),
                              "verified_rows": len(rows), "pairs_by_task":
                                  Counter(v[0]["task"] for v in pairs.values())}
    assert not split_pixels["train"] & split_pixels["held"]
    assert not split_values["train"] & split_values["held"]
    return reports


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent / "data"), indent=2, sort_keys=True))
