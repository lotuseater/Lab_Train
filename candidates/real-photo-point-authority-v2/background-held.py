"""Evaluate the #519 photo gates on #521 with no held-set fitting."""
import gzip
import json
from pathlib import Path
import sys

from PIL import Image
import torch
from torch.nn import functional as F

import importlib.util

spec = importlib.util.spec_from_file_location("background_cv", Path(__file__).with_name("background-gate-cv.py"))
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)
grid = cv.grid
HOME = Path(__file__).resolve().parents[1] / "photo-coordinate-control-v1"
ASSET_PIN = "23539bb76753dee88eef6e5f72a4ffa7451a4b34ed36053ef49f6b0b75dff627"


def records(path, inventory, name):
    raw = (path / name).read_bytes()
    grid.check(cv.hashlib.sha256(raw).hexdigest() == inventory[name]["sha256"], name)
    rows = [json.loads(line) for line in gzip.decompress(raw).splitlines()]
    grid.check(len(rows) == inventory[name]["rows"], "row count")
    return rows


def read_inputs(frames, *, home=HOME, split="held", asset_pin=ASSET_PIN, views=130, rows=1040):
    manifest = json.loads((home / "data/MANIFEST.json").read_bytes())
    grid.check(manifest["asset_manifest_sha256"] == asset_pin and manifest["split"] == split, "held asset pin")
    files = manifest["files"]
    inputs = records(home / "data", files, f"{split}/inputs.jsonl.gz")
    controls = {row["id"]: row for row in records(home / "data", files, f"{split}/controls.jsonl.gz")}
    cache = {}

    def pixels(key):
        if key not in cache:
            with Image.open(frames / (key + ".png")) as image:
                raw = image.convert("RGB").tobytes()
            grid.check(cv.hashlib.sha256(raw).hexdigest() == key, "frame identity")
            rgb = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(448, 448, 3)
            rgb = rgb.permute(2, 0, 1).float() / 255
            magenta = (torch.minimum(rgb[0], rgb[2]) - rgb[1]).clamp_min(0)
            cache[key] = (
                F.interpolate(rgb[None], size=48, mode="area")[0],
                F.adaptive_max_pool2d(magenta[None], 48).mul(255).round().byte(),
            )
        return cache[key]

    names, rgb, clean, cues = [], [], [], []
    for row in inputs:
        first = "first marked" in row["question"] or "першому" in row["question"]
        second = "second marked" in row["question"] or "другому" in row["question"]
        grid.check(first != second, "unknown ordinal")
        final = row["frames"][-1]
        names.append(final)
        photo, reference = pixels(final)
        mark = pixels(row["frames"][int(second)])[1]
        control = controls[row["id"]]
        grid.check(torch.equal(mark, pixels(control["sham_frames"][int(second)])[1]), "sham cue changed")
        grid.check(torch.equal(reference, pixels(control["withheld_frames"][int(second)])[1]), "withheld cue changed")
        rgb.append(photo)
        clean.append(reference)
        cues.append(mark)
    grid.check(len(set(names)) == views and len(names) == rows, "held view count")
    paths = {key: frames / (key + ".png") for key in sorted(set(names))}
    return files, inputs, controls, paths, names, *(torch.stack(items) for items in (rgb, clean, cues))


def score(prediction, key, inputs, controls):
    keys = {row["id"]: row for row in key}
    index = {row["id"]: i for i, row in enumerate(inputs)}
    ordered = [keys[row["id"]] for row in inputs]
    mates = []
    counts = {}
    for row in ordered:
        mate = controls[row["id"]]["donor_id"]
        grid.check(keys[mate]["pair"] == row["pair"] and keys[mate]["world"] == row["world"], "held pair")
        mates.append(index[mate])
        counts[row["pair"]] = counts.get(row["pair"], 0) + 1
    grid.check(len(counts) == 520 and set(counts.values()) == {2}, "pair count")
    masks = torch.tensor([[j % 2 for j, n in enumerate(row["answer"].get("runs", [2304])) for _ in range(n)]
                          for row in ordered]).view(-1, 1, 48, 48).bool()
    mates = torch.tensor(mates)
    positive = masks.flatten(1).any(1)
    grid.check(positive.sum() == 520 and torch.equal(positive, ~positive[mates]), "pair targets")
    worlds = [row["world"] for row in ordered]
    grid.check(len(set(worlds)) == 65, "world count")
    metrics = {}
    for arm, (mask, scores, members) in prediction.items():
        report = grid.ordered(mask, masks, mates, worlds)
        selected = mask.flatten(1).any(1)
        hit = ((mask & masks).sum((1, 2, 3)) / (mask | masks).sum((1, 2, 3)).clamp_min(1)) >= .5
        good = torch.where(positive, hit, ~selected)
        pos, neg = scores[positive], scores[~positive]
        auc = (pos[:, None] > neg).float().mean() + .5 * (pos[:, None] == neg).float().mean()
        report.update(accept=int((selected & positive).sum()), auc=float(auc), clusters={})
        if members is not None:
            report["members_false"] = [int(member[~positive].sum()) for member in members]
        for world in sorted(set(worlds)):
            here = torch.tensor([x == world for x in worlds])
            report["clusters"][world] = [
                int((good & good[mates] & here).sum()) // 2,
                int((selected & ~positive & here).sum()),
                int((selected & positive & here).sum()),
                int((hit & positive & here).sum()),
            ]
        metrics[arm] = report
    return metrics


def main(folder, frames, encoder):
    torch.set_num_threads(2)
    rgb, ref, mem, order, gold, names, _, _, fit, _ = grid.probe.prepare(folder)
    _, _, _, _, static = grid.probe.small_panel()
    train_paths, images, packet, ids, photos, clean, mark, masks, _ = grid.transfer_panel(True)
    inventory, inputs, controls, test_paths, test_ids, test_rgb, test_clean, test_mark = read_inputs(frames)
    grid.check(not (set(train_paths) & set(test_paths)), "duplicate path keys")
    bank = grid.encode(names, static, train_paths | test_paths, images, packet, encoder)["fine28"]
    cue = mem[torch.arange(len(mem)), order][:, None]
    x = grid.features(rgb, ref, cue, names, bank)
    training = grid.features(photos, clean, mark, ids, bank)
    held = grid.features(test_rgb, test_clean, test_mark, test_ids, bank)
    worlds = sorted(set(ids), key=lambda name: (cv.hashlib.sha256(name.encode()).hexdigest(), name))
    fold_of = {name: index % 5 for index, name in enumerate(worlds)}
    groups = torch.tensor([fold_of[name] for name in ids])
    target = masks.flatten(1).any(1).float()
    train_rows = torch.tensor([i for i, name in enumerate(names) if name in fit])
    context, to_score = grid.gate_features(training), grid.gate_features(held)
    for seed in (17, 29):
        draw = torch.randint(len(train_rows), (300, 8), generator=torch.Generator().manual_seed(seed))
        head, gate = grid.train(x, gold, train_rows[draw], False, seed)
        with torch.no_grad():
            logits = head(held)
            mask = logits > 0
            original = gate(to_score).flatten()
            local_train = torch.cat((context, cv.local_evidence(training, head(training))), dim=1)
            local_held = torch.cat((to_score, cv.local_evidence(held, logits)), dim=1)
        prediction = {
            "raw": (mask, torch.zeros_like(original), None),
            "original": (mask & (original > 0).view(-1, 1, 1, 1), original, None),
        }
        for label, train, test in (("refit", context, to_score), ("refit_local", local_train, local_held)):
            _, members = cv.by_fold(train, target, groups, seed, external=test)
            # Average logits from the same five members reconstructed from #519.
            scores = members.mean(0)
            prediction[label] = (mask & (scores > 0).view(-1, 1, 1, 1), scores,
                                 (members > 0) & mask.flatten(1).any(1))
        key = records(HOME / "data", inventory, "held/key.jsonl.gz")
        grid.report(encoder=encoder, seed=seed, held=score(prediction, key, inputs, controls))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
