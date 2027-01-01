"""Frozen codec-only transfer. Use one untransformed #521 source image per creator."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

root = Path("candidates/photo-coordinate-control-v1/assets")
manifest = (root / "MANIFEST.json").read_bytes()
if hashlib.sha256(manifest).hexdigest() != "23539bb76753dee88eef6e5f72a4ffa7451a4b34ed36053ef49f6b0b75dff627":
    raise ValueError("changed #521 assets")
pins = json.loads(manifest)["files"]


def verify(name):
    path = root / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != pins[name]:
        raise ValueError(name)
    return path


def pack(im):
    return base64.b64encode(im.tobytes()).decode()


assets, cases = {}, []
grids = [24, 48, 64]
for line in verify("sources.jsonl").read_text().splitlines():
    row = json.loads(line)
    photo = row["photo_id"]
    anchor = tuple(row["geometry"]["foreground"])
    with Image.open(verify(row["image"])) as image, Image.open(verify(row["mask"])) as mask:
        full = mask.convert("L").point(lambda p: 255 if p else 0)
        if image.size != full.size or not full.getpixel(anchor) or photo in assets:
            raise ValueError(photo)
        assets[photo] = {"size": image.size, "rgb": pack(image.convert("RGB"))}
        case = {"id": photo, "photo": photo, "anchor": anchor,
                "gold": pack(full.point(lambda p: int(p > 0)))}
        for grid in grids:
            small = full.resize((grid, grid), Image.Resampling.BOX).point(lambda p: int(p >= 128))
            case[str(grid)] = pack(small)
        cases.append(case)
if len(cases) != 65:
    raise ValueError("incomplete source set")
script = Path(__file__).with_name("probe-photo-refinement-contrast.mjs")
out = subprocess.run(["node", str(script), str(Path(sys.argv[2]).resolve(strict=True))],
                     input=json.dumps({"assets": assets, "cases": cases, "grids": grids}),
                     text=True, check=True, stdout=subprocess.PIPE)
Path(sys.argv[1]).write_text(out.stdout)
print(json.dumps(json.loads(out.stdout)["summary"], indent=2))
