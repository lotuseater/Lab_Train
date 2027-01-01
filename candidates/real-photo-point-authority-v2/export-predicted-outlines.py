"""Export fixed Qwen masks and pixel-derived points for an independent scorer."""
import hashlib
import importlib.util
import json
from itertools import groupby
from pathlib import Path
import sys

from PIL import Image
import numpy as np
import torch

spec = importlib.util.spec_from_file_location("student", Path(__file__).with_name("mask-teacher.py"))
student = importlib.util.module_from_spec(spec)
spec.loader.exec_module(student)
held_probe = student.held_probe
grid, cv = student.grid, student.cv


def cue_points(inputs, frames):
    result = {}
    for row in inputs:
        second = "second marked" in row["question"] or "другому" in row["question"]
        with Image.open(frames / (row["frames"][int(second)] + ".png")) as marker:
            with Image.open(frames / (row["frames"][-1] + ".png")) as final:
                y, x = np.nonzero(np.any(np.asarray(marker.convert("RGB")) !=
                                         np.asarray(final.convert("RGB")), axis=2))
        grid.check(len(x) > 0 and x.max() - x.min() == y.max() - y.min() == 16, "cue bounds")
        result[row["id"]] = [int((x.max() + x.min()) // 2), int((y.max() + y.min()) // 2)]
    return result


def answer(mask):
    runs = [sum(1 for _ in group) for _, group in groupby(mask.flatten().tolist())]
    if not mask.any():
        return {"status": "target_absent"}
    if mask.flatten()[0]:
        runs.insert(0, 0)
    grid.check(sum(runs) == 2304 and all(n > 0 for n in runs[1:]), "mask encoding")
    return {"status": "outlined", "runs": runs}


def main(folder, frames, output):
    torch.set_num_threads(2)
    grid.check(not output.exists(), "output exists")
    _, _, _, _, _, names, _, _, _, _ = grid.probe.prepare(folder)
    _, _, _, _, static = grid.probe.small_panel()
    paths, images, packet, ids, photos, clean, marks, masks, _ = grid.transfer_panel(True)
    inventory, inputs, controls, held_paths, held_ids, rgb, ref, cues = held_probe.read_inputs(frames)
    points = cue_points(inputs, frames)
    grid.check(not (set(paths) & set(held_paths)), "path overlap")
    bank = grid.encode(names, static, paths | held_paths, images, packet, "qwen-grid")["fine28"]
    train = grid.features(photos, clean, marks, ids, bank)
    test = grid.features(rgb, ref, cues, held_ids, bank)
    del bank
    worlds = sorted(set(ids), key=lambda name: (hashlib.sha256(name.encode()).hexdigest(), name))
    folds = {name: index % 5 for index, name in enumerate(worlds)}
    groups = torch.tensor([folds[name] for name in ids])
    target = masks.flatten(1).any(1).float()
    train_context, held_context = grid.gate_features(train), grid.gate_features(test)
    predictions, replay = [], {}
    for seed in (17, 29):
        head, _ = grid.train(train, masks.float(), student.draws(len(train), seed), False, seed)
        _, members = cv.by_fold(train_context, target, groups, seed, external=held_context)
        scores = members.mean(0)
        with torch.no_grad():
            raw = head(test) > 0
            gated = raw & (scores > 0).view(-1, 1, 1, 1)
        replay[seed] = (gated, scores, None)
        for index, row in enumerate(inputs):
            predictions.append({"id": row["id"], "seed": seed, "frame_sha256": row["frames"][-1],
                                "point_px": points[row["id"]], "grid_size": 48,
                                "answer": answer(gated[index])})

    grid.check(len(predictions) == 2080, "prediction count")
    output.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in predictions))
    # Verify against the existing #530 receipt after the predictions are fixed.
    key = held_probe.records(held_probe.HOME / "data", inventory, "held/key.jsonl.gz")
    baseline = json.loads(Path(__file__).with_name("mask-teacher-results.json").read_bytes())
    for row in baseline:
        seed = row["seed"]
        got = held_probe.score({"gold": replay[seed]}, key, inputs, controls)["gold"]
        expected = row["held"]["gold"]
        for field in ("both", "false", "correct", "accept", "macro", "by_photo", "clusters"):
            grid.check(got[field] == expected[field], f"#530 replay drift {seed} {field}")
    grid.report(rows=len(predictions), sha256=hashlib.sha256(output.read_bytes()).hexdigest(), replay="#530")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
