"""Train a background gate on matched source and update budgets."""
from collections import defaultdict
import hashlib
import importlib.util
from pathlib import Path
import sys

import torch
from torch import nn
from torch.nn import functional as F

spec = importlib.util.spec_from_file_location("student", Path(__file__).with_name("mask-teacher.py"))
student = importlib.util.module_from_spec(spec)
spec.loader.exec_module(student)
held, grid, cv = student.held_probe, student.grid, student.cv
EDGE = Path(__file__).resolve().parents[1] / "photo-hard-edge-train-v1"
EDGE_PIN = "64cc5b9872e907ea596f0713515c329119f16e53b584695c96ce23f580117b95"


def rank(name):
    return hashlib.sha256(name.encode()).hexdigest()


def group_context(context, target, names, prefix):
    values = defaultdict(lambda: [[], []])
    for index, name in enumerate(names):
        values[prefix + name][int(target[index])].append(context[index])
    return {world: tuple(torch.stack(arm) for arm in pair) for world, pair in values.items()}


def fit_gate(context, evaluation, seed):
    # First choose a source and a label, then a view/prompt from that source.
    worlds = sorted(context, key=lambda name: (rank(name), name))
    grid.check(len(worlds) == 95, "matched source budget")
    values = [context[world] for world in worlds]
    means = torch.stack([torch.stack([x.mean(0) for x in pair]).mean(0) for pair in values])
    seconds = torch.stack([torch.stack([x.square().mean(0) for x in pair]).mean(0) for pair in values])
    center = means.mean(0)
    scale = (seconds.mean(0) - center.square()).clamp_min(1e-8).sqrt()
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(center.numel(),24), nn.SiLU(), nn.Linear(24,1))
    opt = torch.optim.AdamW(head.parameters(), lr=.003)
    rng = torch.Generator().manual_seed(seed)
    draws = torch.randint(95, (300, 32), generator=rng)
    variants = torch.rand((300,32), generator=rng)
    y = torch.arange(32).remainder(2).float()
    for indices, view in zip(draws, variants, strict=True):
        z = []
        for i, choice, label in zip(indices.tolist(), view.tolist(), y.int().tolist(), strict=True):
            options = values[i][label]
            z.append(options[int(choice * len(options))])
        logits = head((torch.stack(z) - center) / scale).flatten()
        loss = F.binary_cross_entropy_with_logits(logits, y, pos_weight=torch.tensor(.30))
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        return head((evaluation - center) / scale).flatten()


def main(test_frames, edge_frames):
    torch.set_num_threads(2)
    old_paths, _, _, old_ids, old_rgb, old_ref, old_mark, old_masks, _ = grid.transfer_panel(True)
    tif, ti, tc, tp, tn, tr, tf, tm = held.read_inputs(test_frames)
    eif, ei, _, ep, en, er, ef, em = held.read_inputs(
        edge_frames, home=EDGE, split="train", asset_pin=EDGE_PIN, views=190, rows=1520
    )
    paths = old_paths | tp | ep
    grid.check(len(paths) == 445, "train/held frame collision")
    bank = grid.grid_caches(paths, "qwen-grid")["fine28"]
    x = grid.features(old_rgb, old_ref, old_mark, old_ids, bank)
    e = grid.features(er, ef, em, en, bank)
    t = grid.features(tr, tf, tm, tn, bank)
    del bank
    edge_key = {row["id"]: row for row in held.records(EDGE / "data", eif, "train/key.jsonl.gz")}
    edge_ids = [edge_key[row["id"]]["world"] for row in ei]
    edge_target = [edge_key[row["id"]]["answer"]["status"] == "outlined" for row in ei]
    old_target = old_masks.flatten(1).any(1).float()
    train, edge, test = [grid.gate_features(value) for value in (x, e, t)]
    og = group_context(train, old_target, old_ids, "a:")
    eg = group_context(edge, edge_target, edge_ids, "b:")
    grid.check(len(og)==125 and len(eg)==95, "independent source counts")
    prev = sorted(og, key=lambda name: (rank(name), name))
    hard = sorted(eg, key=lambda name: (rank(name), name))
    orig_worlds = sorted(set(old_ids), key=lambda name: (rank(name), name))
    old_folds = {name: i % 5 for i,name in enumerate(orig_worlds)}
    fold_ids = torch.tensor([old_folds[name] for name in old_ids])
    selections = {
        "old95": {k: og[k] for k in prev[:95]},
        "edge95": eg,
        "mixed95": {k: og[k] for k in prev[:47]} | {k: eg[k] for k in hard[:48]},
    }
    predictions = {}
    for seed in (17, 29):
        head, _ = grid.train(x, old_masks.float(), student.draws(len(x), seed), False, seed)
        with torch.no_grad():
            raw = head(t) > 0
        _, members = cv.by_fold(train, old_target, fold_ids, seed, external=test)
        scores = {"original": members.mean(0)}
        for label, context in selections.items():
            scores[label] = fit_gate(context, test, seed)
        predictions[seed] = {arm: (raw & (val > 0).view(-1,1,1,1), val, None)
                             for arm,val in scores.items()}
    key = held.records(held.HOME / "data", tif, "held/key.jsonl.gz")
    for seed, prediction in predictions.items():
        grid.report(seed=seed, held=held.score(prediction, key, ti, tc))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
