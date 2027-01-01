"""Materialize train-only semantic anchors and point-conditioned compact masks."""
import argparse
import hashlib
import json
import pathlib
from collections import Counter

from PIL import Image, ImageChops

GRID = 24
ROOT = pathlib.Path(__file__).resolve().parent.parent
PARENT = ROOT / "real-photo-referents-v2/data"
SEMANTIC = ROOT / "real-photo-semantic-referents-v1/data"
STATUSES = {"outlined", "target_absent", "ambiguous_target"}

def table(path, key, split=None):
    out = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if split is not None and row.get("split") != split:
            continue
        identity = row[key]
        if identity in out:
            raise ValueError("duplicate " + str(path))
        out[identity] = row
    return out

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def train_file(relative, kind):
    name = pathlib.PurePosixPath(relative)
    if name.is_absolute() or ".." in name.parts or name.parts[:2] != ("train", kind):
        raise ValueError("source outside the train " + kind + " partition")
    path = (PARENT / name).resolve(strict=True)
    if not path.is_relative_to((PARENT / "train" / kind).resolve(strict=True)):
        raise ValueError("resolved source outside train partition")
    return path

def runs_for(binary):
    runs = [0]
    active = 0
    for p in binary.getdata():
        b = int(p != 0)
        if b != active:
            runs.append(1)
            active = b
        else:
            runs[-1] += 1
    return runs

def unpack(runs):
    if not runs or type(runs[0]) is not int or runs[0] < 0:
        raise ValueError("invalid initial zero run")
    if any(type(n) is not int or n <= 0 for n in runs[1:]) or sum(runs) != GRID * GRID:
        raise ValueError("invalid alternating run lengths")
    pixels = bytes(v for i,n in enumerate(runs) for v in [255 * (i % 2)] * n)
    return Image.frombytes("L",(GRID,GRID),pixels)

def point_pixel(point, size):
    if len(point) != 2 or any(type(v) is not int or not 0 <= v <= 1000 for v in point):
        raise ValueError("invalid anchor")
    return tuple(round(v * (d - 1) / 1000) for v,d in zip(point,size,strict=True))

def prepare(args):
    prompts = table(SEMANTIC/"train/input.jsonl","id")
    keys = table(SEMANTIC/"train/key.jsonl","id")
    targets = table(PARENT/"train/targets.jsonl","target_id")
    sources = table(PARENT/"sources.jsonl","photo_id",split="train")
    if prompts.keys() != keys.keys() or not prompts:
        raise ValueError("train input/key join mismatch")
    metrics, counts, cache, rows = {}, Counter(), {}, []
    images = set()
    for id, row in prompts.items():
        key = keys[id]
        source = sources[key["photo_id"]]
        if key["status"] not in STATUSES or row["image"] != source["image"]:
            raise ValueError("train status or image join mismatch: " + id)
        image = train_file(row["image"],"images")
        if image not in images:
            if digest(image) != source["image_sha256"]:
                raise ValueError("photo hash mismatch: " + id)
            with Image.open(image) as photo:
                if photo.size != (source["width"],source["height"]):
                    raise ValueError("photo dimensions mismatch: " + id)
            images.add(image)
        common = {"image":row["image"],"image_sha256":source["image_sha256"],
                  "size":[source["width"],source["height"]],"language":key["language"],
                  "photo_id":source["photo_id"],"source_group":source["source_group"],"split":"train"}
        target_status = key["status"]
        answer = {"status":target_status}
        lang = key["language"]
        if lang not in ("en","uk"):
            raise ValueError("unexpected language")
        task = ("Identify the requested object. Return JSON: status outlined and point [x,y] in 0–1000 "
                "on the entire original photo, or status target_absent or ambiguous_target.") if lang == "en" else (
                "Знайди вказаний об’єкт. Поверни JSON: status outlined і point [x,y] у межах 0–1000 на "
                "всьому початковому фото або status target_absent чи ambiguous_target.")
        if target_status == "outlined":
            target = targets[key["target_id"]]
            if target["photo_id"] != key["photo_id"]:
                raise ValueError("target from another photo: " + id)
            point = target["point"]
            target_id = key["target_id"]
            if target_id not in cache:
                path = train_file(target["mask"],"masks")
                if digest(path) != target["mask_sha256"]:
                    raise ValueError("mask hash mismatch: " + id)
                with Image.open(path) as image_mask:
                    mask = image_mask.convert("L").point(lambda v:255 if v else 0)
                if list(mask.size) != common["size"] or not mask.getpixel(point_pixel(point,mask.size)):
                    raise ValueError("mask/source shape or anchor mismatch: " + id)
                grid = mask.resize((GRID,GRID),Image.Resampling.BOX).point(lambda n:255 if n >= 128 else 0)
                if not grid.getbbox():
                    raise ValueError("coarse mask erased target: " + id)
                runs = runs_for(grid)
                decoded = unpack(runs)
                if decoded.tobytes() != grid.tobytes():
                    raise ValueError("mask round-trip failed")
                restored = decoded.resize(mask.size,Image.Resampling.NEAREST)
                hit = ImageChops.darker(mask,restored).histogram()[255]
                union = ImageChops.lighter(mask,restored).histogram()[255]
                cache[target_id] = runs
                metrics[target_id] = {"iou":hit/union,"runs":len(runs)}
            answer["point"] = point
            geometry_task = ("Draw the requested object as a 24×24 mask over the whole original image. Return "
                             "JSON status outlined and runs (row-major alternating background/foreground run lengths starting with background)."
                            if lang == "en" else
                            "Побудуй маску 24×24 для об’єкта на всьому початковому фото. Поверни JSON status outlined "
                            "і runs (почергові довжини фону й об’єкта від початку рядкового порядку, спочатку фон).")
            rows.append({**common,"id":id+"-mask","task":"point_conditioned_mask",
                         "prompt":row["prompt"]+" "+geometry_task,"anchor":point,
                         "answer":{"status":"outlined","runs":cache[target_id]}})
            counts["point_conditioned_mask"] += 1
        elif key.get("target_id") is not None:
            raise ValueError("abstention has target")
        rows.append({**common,"id":id+"-anchor","task":"unassisted_anchor","prompt":row["prompt"]+" "+task,"answer":answer})
        counts["unassisted_"+target_status] += 1
    args.out.mkdir(exist_ok=False)
    examples = args.out/"train.jsonl"
    examples.write_text("".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in rows))
    ious = sorted(m["iou"] for m in metrics.values())
    report = {"rows":len(rows),"photos":len(images),"target_masks":len(metrics),"counts":dict(counts),
              "grid_side":GRID,"min_iou":min(ious),"median_iou":ious[len(ious)//2],
              "mean_iou":sum(ious)/len(ious),"max_runs":max(m["runs"] for m in metrics.values()),
              "train_jsonl_sha256":digest(examples),"by_target":metrics}
    (args.out/"audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="by_target"}))
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=pathlib.Path,required=True)
    prepare(p.parse_args())
