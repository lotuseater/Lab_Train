"""Join blind Qwen predictions with protected photo labels and native masks."""
import argparse
import importlib.util
from functools import lru_cache
import gzip
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, distance_transform_edt

spec = importlib.util.spec_from_file_location("risk", Path(__file__).with_name("photo-risk-policy.py"))
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


def pinned(path, sha):
    raw = path.read_bytes()
    policy.require(policy.digest(raw) == policy.pin(sha), f"checksum changed for {path.name}")
    return raw


def packet_rows(data, inventory, path):
    item = inventory[path]
    raw = pinned(data / path, item["sha256"])
    rows = [json.loads(line) for line in gzip.decompress(raw).splitlines()]
    policy.require(len(rows) == item["rows"], "wrong row count")
    return rows


def raw_canvas(runs):
    policy.require(isinstance(runs, list), "RLE list expected")
    if not runs:
        return Image.new("L", (448, 448))
    policy.require(len(runs) >= 2 and len(runs) <= 2305 and
                   all(type(n) is int and (n >= 0 if i == 0 else n > 0)
                       for i, n in enumerate(runs)) and sum(runs) == 2304, "bad 48-grid RLE")
    mask = np.repeat(np.arange(len(runs), dtype=np.uint8) % 2, runs).reshape(48, 48) * 255
    return Image.fromarray(mask).resize((448, 448), Image.Resampling.NEAREST)


def shift(mask, dx):
    shifted = Image.new("L", (448, 448))
    shifted.paste(mask, (dx, 0))
    return shifted


def restore(mask, meta, side):
    policy.require(type(side) is int and side in (0, 1), "bad transform side")
    geo = meta["geometry"]
    mask = shift(mask, -geo["paired_offset_x"])
    if side:
        mask = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    mask = shift(mask, -geo["centered_dx"])
    x, y = meta["canvas_offset"]
    w, h = meta["canvas_crop_size"]
    policy.require(0 <= x < x + w <= 448 and 0 <= y < y + h <= 448, "bad crop")
    return np.asarray(mask.crop((x, y, x + w, y + h)).resize(tuple(meta["photo_size"]),
                         Image.Resampling.NEAREST)) > 0


def metrics(pred, target):
    if not pred.any():
        return 0.0, 0.0
    union = np.count_nonzero(pred | target)
    iou = np.count_nonzero(pred & target) / union
    boundary = pred & ~binary_erosion(pred)
    truth_boundary = target & ~binary_erosion(target)
    precision = np.mean(distance_transform_edt(~truth_boundary)[boundary] <= 3.)
    recall = np.mean(distance_transform_edt(~boundary)[truth_boundary] <= 3.)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.
    return float(iou), float(f1)


def join(home, split, manifest_sha, native_sha, prediction):
    data = home / "data"
    manifest = json.loads(pinned(data / "MANIFEST.json", manifest_sha))
    policy.require(manifest["split"] == split, "wrong dataset role")
    path = f"{split}/inputs.jsonl.gz"
    policy.require(prediction["input_sha256"] == manifest["files"][path]["sha256"], "wrong input packet")
    prompts = packet_rows(data, manifest["files"], path)
    keys = {r["id"]: r for r in packet_rows(data, manifest["files"], f"{split}/key.jsonl.gz")}
    native = home / "native-masks"
    metadata = {r["world"]: r for r in map(json.loads, pinned(native / "manifest.jsonl", native_sha).splitlines())}
    assets = home / "assets"
    asset_manifest = json.loads(pinned(assets / "MANIFEST.json", manifest["asset_manifest_sha256"]))
    source_rows = pinned(assets / "sources.jsonl", asset_manifest["files"]["sources.jsonl"])
    sources = {r["photo_id"]: r for r in map(json.loads, source_rows.splitlines())}
    policy.require(len(sources) == len(metadata) == manifest["worlds"] and sources.keys() == metadata.keys(),
                   "missing native sources")
    predictions = prediction["rows"]
    policy.require(len(predictions) == len(prompts) == len(keys), "missing prediction or label")

    @lru_cache(maxsize=2)
    def native_gold(world):
        meta = metadata[world]
        policy.require(meta["file"] == world + ".png", "bad native file name")
        raw = pinned(native / meta["file"], meta["sha256"])
        with Image.open(io.BytesIO(raw)) as im:
            policy.require(list(im.size) == meta["annotation_size"], "wrong annotation size")
            gold = np.asarray(im.convert("L").resize(tuple(meta["photo_size"]), Image.Resampling.NEAREST)) > 0
        policy.require(gold.any(), "empty upstream annotation")
        return gold

    @lru_cache(maxsize=32)
    def native_scores(world, side, runs):
        return metrics(restore(raw_canvas(list(runs)), metadata[world], side), native_gold(world))

    rows = []
    for row, prompt in zip(predictions, prompts, strict=True):
        policy.require(row["id"] == prompt["id"] and row["frame_sha256"] == prompt["frames"][-1],
                       "prediction does not match ordered prompt pixels")
        target = keys.pop(row["id"])
        source = sources[target["world"]]
        meta = metadata[target["world"]]
        policy.require(meta["geometry"] == source["geometry"] and meta["canvas_offset"] == source["offset"]
                       and meta["canvas_crop_size"] == source["crop_size"], "geometry source mismatch")
        policy.require(row["grid_size"] == 48 and row["raw_nonempty"] is bool(row["runs"]), "mask format")
        runs = row["runs"]
        raw_canvas(runs)
        state = target["answer"]["status"]
        policy.require(state in ("outlined", "target_absent"), "bad gold status")
        creator = source["source_rights"]["creator_profile"].strip().rstrip("/").casefold()
        digest_name = lambda name: policy.digest(name.encode())
        item = {"id": row["id"], "pair": target["pair"], "source": digest_name(source["photo_id"]),
                "creator": digest_name(creator), "duplicate": digest_name(source["duplicate_family"]),
                "family": source["family"], "present": state == "outlined", "raw_nonempty": bool(runs),
                "baseline_logit": policy.number(row["baseline_logit"]),
                "candidate_logit": policy.number(row["candidate_logit"])}
        if item["present"]:
            item["iou"], item["boundary_f1"] = native_scores(target["world"], target["side"], tuple(runs))
        rows.append(item)
    result = {"split": split, "manifest_sha256": manifest_sha,
              "provenance": prediction["provenance"], "rows": rows}
    policy.validate(result, split, True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("home", type=Path)
    parser.add_argument("prediction", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", choices=("calibration", "test"), required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--native-sha256", required=True)
    parser.add_argument("--prediction-sha256", required=True)
    args = parser.parse_args()
    policy.require(not args.output.exists(), "joined output exists")
    predictions = json.loads(pinned(args.prediction, args.prediction_sha256))
    result = join(args.home, args.split, args.manifest_sha256, args.native_sha256, predictions)
    data = (json.dumps(result, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as output:
        output.write(data)
    print(json.dumps({"rows": len(result["rows"]), "joined_sha256": policy.digest(data)}))


if __name__ == "__main__":
    main()
