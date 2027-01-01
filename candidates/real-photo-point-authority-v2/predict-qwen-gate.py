"""Export fixed Qwen scores from prompts and pixels. No answer key is accepted."""
import argparse
import gzip
import importlib.util
import json
from itertools import groupby
from pathlib import Path

from PIL import Image
import torch
from torch.nn import functional as F

spec = importlib.util.spec_from_file_location("fixed_calibration", Path(__file__).with_name("calibrate-qwen-gate.py"))
calibration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calibration)
policy = calibration.policy


def read_prompts(path, sha, frames):
    data = path.read_bytes()
    policy.require(policy.digest(data) == policy.pin(sha), "input packet changed")
    prompts = [json.loads(line) for line in gzip.decompress(data).splitlines()]
    cache = {}

    def load_pixels(key):
        policy.pin(key)
        if key not in cache:
            with Image.open(frames / (key + ".png")) as src:
                im = src.convert("RGB")
                raw = im.tobytes()
            policy.require(im.size == (448, 448) and policy.digest(raw) == key, "wrong decoded frame")
            rgb = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(448, 448, 3)
            rgb = rgb.permute(2, 0, 1).float() / 255
            cue = (torch.minimum(rgb[0], rgb[2]) - rgb[1]).clamp_min(0)
            cache[key] = (F.interpolate(rgb[None], size=48, mode="area")[0],
                          F.adaptive_max_pool2d(cue[None], 48).mul(255).round().byte())
        return cache[key]

    names, rgb, reference, cues = [], [], [], []
    seen = set()
    for item in prompts:
        policy.require(set(item) == {"id", "question", "frames"}, "runner inputs must contain only prompts and frames")
        policy.require(isinstance(item["id"], str) and item["id"] and item["id"] not in seen,
                       "bad or repeated row ID")
        seen.add(item["id"])
        first = "first marked" in item["question"] or "першому" in item["question"]
        second = "second marked" in item["question"] or "другому" in item["question"]
        policy.require(first != second and len(item["frames"]) == 3, "unsupported order prompt")
        key = item["frames"][-1]
        photo, clean = load_pixels(key)
        rgb.append(photo)
        reference.append(clean)
        cues.append(load_pixels(item["frames"][int(second)])[1])
        names.append(key)
    policy.require(seen, "empty input")
    paths = {k: frames / (k + ".png") for k in sorted(set(names))}
    return prompts, (paths, names, *(torch.stack(items) for items in (rgb, reference, cues)))


def rle(mask):
    flat = mask.flatten().tolist()
    if not any(flat):
        return []
    runs = [sum(1 for _ in items) for _, items in groupby(flat)]
    return [0, *runs] if flat[0] else runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("frames", type=Path)
    parser.add_argument("edge_frames", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--input-sha256", required=True)
    args = parser.parse_args()
    policy.require(not args.output.exists(), "prediction packet exists")
    torch.set_num_threads(2)
    prompts, pixels = read_prompts(args.input, args.input_sha256, args.frames)
    raw, baseline, candidate, provenance = calibration.predict(pixels, args.edge_frames)
    rows = []
    for i, row in enumerate(prompts):
        runs = rle(raw[i])
        rows.append({"id": row["id"], "frame_sha256": row["frames"][-1],
                     "raw_nonempty": bool(runs), "runs": runs, "grid_size": 48,
                     "baseline_logit": policy.number(float(baseline[i])),
                     "candidate_logit": policy.number(float(candidate[i]))})
    with args.output.open("x", encoding="utf-8") as output:
        json.dump({"input_sha256": args.input_sha256, "provenance": provenance,
                   "rows": rows}, output, sort_keys=True, allow_nan=False)
        output.write("\n")
    print(json.dumps({"rows": len(rows), "prediction_sha256": policy.digest(args.output.read_bytes())}))


if __name__ == "__main__":
    main()
