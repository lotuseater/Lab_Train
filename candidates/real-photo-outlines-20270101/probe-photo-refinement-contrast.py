import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

root = Path("candidates/real-photo-point-authority-v2/data")
manifest = (root/"MANIFEST.json").read_bytes()
assert hashlib.sha256(manifest).hexdigest() == "1062f60809fa0e5e9c9bb1264599cde3f5e747bc00638c91e336f497e6d51b25"
pins = json.loads(manifest)["files"]


def verify(name):
    path = root/name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pins[name], name
    return path


def rows(name):
    return [json.loads(line) for line in verify(name).read_text().splitlines()]


def pack(data):
    return base64.b64encode(data).decode()


def mask_from_runs(runs, size):
    assert sum(runs) == size*size
    return bytes(value for i, count in enumerate(runs) for value in [i % 2] * count)


photos = {r["photo_id"]: r for r in rows("sources.jsonl") if r["split"] == "held"}
masks = {r["target_id"]: r for r in rows("held/masks.jsonl")}
inputs = {r["id"]: r for r in rows("held/inputs.jsonl")}
assets = {}
cases = []
for target in rows("held/targets.jsonl"):
    if target["language"] != "en" or target["answer"]["status"] != "outlined":
        continue
    photo_id = target["photo_id"]
    photo = photos[photo_id]
    source = inputs[target["id"]]
    assert source["image"] == photo["image"]
    if photo_id not in assets:
        assert pins[photo["image"]] == photo["image_sha256"]
        with Image.open(verify(photo["image"])) as im:
            assert list(im.size) == photo["size"]
            assets[photo_id] = {"size": photo["size"], "rgb": pack(im.convert("RGB").tobytes())}
    ref = masks[target["target_id"]]
    assert pins[ref["mask"]] == ref["mask_sha256"]
    with Image.open(verify(ref["mask"])) as image:
        assert list(image.size) == photo["size"]
        full = image.convert("L").point(lambda x: 255 if x else 0)
    small = full.resize((24,24),Image.Resampling.BOX).point(lambda x: int(x>=128))
    compact48 = mask_from_runs(target["answer"]["runs"],48)
    independent48 = full.resize((48,48),Image.Resampling.BOX).point(lambda x: int(x>=128))
    assert independent48.tobytes() == compact48
    cases.append({"photo":photo_id,"id":target["target_id"],"24":pack(small.tobytes()),
                  "48":pack(compact48),"gold":pack(full.point(lambda x:int(bool(x))).tobytes()),
                  "anchor":[round(point*(axis-1)/1000) for point,axis in zip(source["anchor"],photo["size"],strict=True)]})
assert len(cases)==28 and len(assets)==14
script = Path(__file__).with_name("probe-photo-refinement-contrast.mjs")
command = ["node", str(script)]
if len(sys.argv) == 3:
    command.append(str(Path(sys.argv[2]).resolve(strict=True)))
out = json.loads(subprocess.run(command,input=json.dumps({"assets":assets,"cases":cases}),
                                text=True, check=True,capture_output=True).stdout)
assert abs(out["summary"]["48"]["raw"]["iou"] - .9126817821279947)<1e-10
assert abs(out["summary"]["48"]["refined"]["iou"] - .8834340576797448)<1e-10
Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out["summary"],sort_keys=True))
