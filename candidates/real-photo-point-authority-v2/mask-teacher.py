"""Test offline DINOv2 mask supervision with a Qwen-only student."""
import hashlib
import importlib.util
from pathlib import Path
import sys

import torch

spec = importlib.util.spec_from_file_location("held_probe", Path(__file__).with_name("background-held.py"))
held_probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(held_probe)
grid = held_probe.grid
cv = held_probe.cv


def draws(size, seed):
    return torch.randint(size, (300, 8), generator=torch.Generator().manual_seed(seed))


def main(folder, frames):
    torch.set_num_threads(2)
    rgb, ref, mem, order, gold, names, _, _, fit, _ = grid.probe.prepare(folder)
    _, _, _, _, static = grid.probe.small_panel()
    train_paths, images, packet, ids, photos, clean, mark, masks, _ = grid.transfer_panel(True)
    inventory, inputs, controls, held_paths, held_ids, held_rgb, held_clean, held_mark = held_probe.read_inputs(frames)
    grid.check(not (set(train_paths) & set(held_paths)), "path overlap")
    cue = mem[torch.arange(len(mem)), order][:, None]
    reference_rows = torch.tensor([i for i, name in enumerate(names) if name in fit])
    worlds = sorted(set(ids), key=lambda name: (hashlib.sha256(name.encode()).hexdigest(), name))
    fold_of = {name: index % 5 for index, name in enumerate(worlds)}
    groups = torch.tensor([fold_of[name] for name in ids])
    target = masks.flatten(1).any(1).float()

    # The DINOv2 branch receives training photos only.
    bank = grid.encode(names, static, train_paths, images, packet, "dino-grid")["fine28"]
    dino_ref = grid.features(rgb, ref, cue, names, bank)
    dino_train = grid.features(photos, clean, mark, ids, bank)
    del bank
    teacher = {}
    for seed in (17, 29):
        head, _ = grid.train(dino_ref, gold, reference_rows[draws(len(reference_rows), seed)], False, seed)
        with torch.no_grad():
            teacher[seed] = head(dino_train).sigmoid()
    del dino_ref, dino_train

    bank = grid.encode(names, static, train_paths | held_paths, images, packet, "qwen-grid")["fine28"]
    reference = grid.features(rgb, ref, cue, names, bank)
    train = grid.features(photos, clean, mark, ids, bank)
    held = grid.features(held_rgb, held_clean, held_mark, held_ids, bank)
    del bank
    train_context, held_context = grid.gate_features(train), grid.gate_features(held)
    predictions = {}
    for seed in (17, 29):
        original, _ = grid.train(reference, gold, reference_rows[draws(len(reference_rows), seed)], False, seed)
        with torch.no_grad():
            self_targets = original(train).sigmoid()
        _, members = cv.by_fold(train_context, target, groups, seed, external=held_context)
        scores = members.mean(0)
        heads = {"original": original}
        dose = draws(len(train), seed)
        for arm, soft in (("gold", None), ("qwen_teacher", self_targets), ("dino_teacher", teacher[seed])):
            heads[arm], _ = grid.train(train, masks.float(), dose, False, seed, soft_targets=soft)

        predictions[seed] = {}
        with torch.no_grad():
            for arm, head in heads.items():
                raw = head(held) > 0
                predictions[seed][arm + "_raw"] = (raw, torch.zeros_like(scores), None)
                predictions[seed][arm] = (raw & (scores > 0).view(-1, 1, 1, 1), scores, None)

    key = held_probe.records(held_probe.HOME / "data", inventory, "held/key.jsonl.gz")
    for seed, prediction in predictions.items():
        grid.report(seed=seed, held=held_probe.score(prediction, key, inputs, controls))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
