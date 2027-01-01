"""Apply the existing #470 adaptive filter to frozen #536 predictions."""
import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import subprocess

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "photo-coordinate-control-v1"
spec = importlib.util.spec_from_file_location("joiner", Path(__file__).with_name("join-photo-predictions.py"))
joiner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(joiner)
policy = joiner.policy
PREDICTION_PIN = "e01ea258ce0c462673e829838516d7f6164a337a5571258f5c753651a9124da1"
ASSET_PIN = "23539bb76753dee88eef6e5f72a4ffa7451a4b34ed36053ef49f6b0b75dff627"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def transform(mask, geometry, side):
    centered = joiner.shift(mask, geometry["centered_dx"])
    if side:
        centered = centered.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return joiner.shift(centered, geometry["paired_offset_x"])


def refine(exe, rgb, raw, point):
    x, y = point
    if not raw[y, x]:
        return raw, "raw_anchor_miss"
    index = y * 448 + x
    packet = raw.astype(np.uint8).tobytes() + rgb
    run = subprocess.run([str(exe), "448", "448", "48", str(index)], input=packet,
                         capture_output=True, check=True, timeout=30)
    header, pixels = run.stdout.split(b"\n", 1)
    info = json.loads(header)
    result = np.frombuffer(pixels, dtype=np.uint8).reshape(448, 448)
    policy.require(result.max() <= 1 and result[y, x] == 1, "refiner mask/anchor contract")
    changed = int(np.count_nonzero(result != raw))
    if info["reason"] == "applied":
        policy.require(0 < changed == info["proposed"] <= info["budget"], "refiner budget")
    else:
        policy.require(changed == 0, "fallback modified mask")
    return result > 0, info["reason"]


def summary(rows):
    positives = [r for r in rows if r["positive"]]
    accepted = [r for r in positives if r["selected"]]
    pairs = defaultdict(list)
    for row in rows:
        pairs[row["pair"]].append(row)
    policy.require(all(len(v) == 2 and v[0]["positive"] != v[1]["positive"] for v in pairs.values()), "invalid pair")
    means = {}
    for arm in ("raw", "refined"):
        means[arm] = {
            "iou_all": sum(r[arm][0] for r in positives) / len(positives),
            "f1_all": sum(r[arm][1] for r in positives) / len(positives),
            "iou_accepted": sum(r[arm][0] for r in accepted) / len(accepted),
            "f1_accepted": sum(r[arm][1] for r in accepted) / len(accepted),
            "correct": sum(r[arm][0] >= .5 for r in positives),
            "both": sum(all(r[arm][0] >= .5 if r["positive"] else not r["selected"] for r in pair)
                        for pair in pairs.values()),
        }
    return {"positive": len(positives), "accepted": len(accepted),
            "false": sum(not r["positive"] and r["selected"] for r in rows),
            "reasons": dict(Counter(r["reason"] for r in rows)), **means}


def interval(rows, metric):
    by_world = defaultdict(list)
    for row in rows:
        if row["positive"]:
            by_world[row["world"]].append(row["refined"][metric] - row["raw"][metric])
    means = [sum(by_world[k]) / len(by_world[k]) for k in sorted(by_world)]
    policy.require(len(means) == 65, "wrong independent source count")
    rng = random.Random(17)
    samples = sorted(sum(rng.choices(means, k=65)) / 65 for _ in range(10000))
    return [sum(means) / 65, samples[250], samples[9749]]


def main(predictions, frame_dir, executable):
    assets = ROOT / "assets"
    manifest = json.loads(joiner.pinned(assets / "MANIFEST.json", ASSET_PIN))
    src = {r["photo_id"]: r for r in map(json.loads, joiner.pinned(
        assets / "sources.jsonl", manifest["files"]["sources.jsonl"]).splitlines())}
    data = ROOT / "data"
    metadata = json.loads((data / "MANIFEST.json").read_bytes())
    policy.require(metadata["asset_manifest_sha256"] == ASSET_PIN, "wrong pack")
    inputs = {r["id"]: r for r in joiner.packet_rows(data, metadata["files"], "held/inputs.jsonl.gz")}
    keys = {r["id"]: r for r in joiner.packet_rows(data, metadata["files"], "held/key.jsonl.gz")}
    selected, seen, cached_frames, cached_gold, memo = defaultdict(list), set(), {}, {}, {}
    for row in map(json.loads, joiner.pinned(predictions, PREDICTION_PIN).splitlines()):
        key, prompt = keys[row["id"]], inputs[row["id"]]
        seed, ident = row["seed"], row["id"]
        policy.require(seed in (17,29) and (seed, ident) not in seen and row["grid_size"] == 48, "wrong prediction identity")
        seen.add((seed, ident))
        frame, world, side = row["frame_sha256"], key["world"], key["side"]
        policy.require(prompt["frames"][-1] == frame and row["point_px"] == key["anchor"], "frame or anchor mismatch")
        if frame not in cached_frames:
            with Image.open(frame_dir / (frame + ".png")) as image:
                rgb = image.convert("RGB").tobytes()
            policy.require(digest(rgb) == frame, "decoded frame mismatch")
            cached_frames[frame] = rgb
        positive = key["answer"]["status"] == "outlined"
        present = row["answer"]["status"] == "outlined"
        policy.require(present or row["answer"] == {"status": "target_absent"}, "unsupported prediction status")
        score_before, score_after, reason = (0., 0.), (0., 0.), "absent"
        if present:
            mkey = (frame, tuple(row["point_px"]), tuple(row["answer"]["runs"]))
            if mkey not in memo:
                raw = np.asarray(joiner.raw_canvas(row["answer"]["runs"])) > 0
                refined, reason = refine(executable, cached_frames[frame], raw, row["point_px"])
                memo[mkey] = raw, refined, reason
            raw, refined, reason = memo[mkey]
            if positive:
                if (world, side) not in cached_gold:
                    source = src[world]
                    joiner.pinned(assets / source["mask"], manifest["files"][source["mask"]])
                    with Image.open(assets / source["mask"]) as im:
                        cached_gold[(world, side)] = np.asarray(transform(im.convert("L"), source["geometry"], side)) > 0
                target = cached_gold[(world, side)]
                score_before = joiner.metrics(raw, target)
                score_after = joiner.metrics(refined, target)
        selected[seed].append({"id": ident, "world": world, "pair": key["pair"], "positive": positive,
                               "selected": present, "reason": reason, "raw": score_before, "refined": score_after})
    policy.require(len(seen) == 2080 and len(selected[17]) == len(selected[29]) == 1040, "incomplete predictions")
    result = {"seeds": {str(s): summary(rows) for s, rows in selected.items()},
              "iou_cluster": interval(selected[17] + selected[29], 0),
              "f1_cluster": interval(selected[17] + selected[29], 1)}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("predictions", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument("refiner", type=Path)
    v = p.parse_args()
    main(v.predictions, v.frames, v.refiner.resolve())
