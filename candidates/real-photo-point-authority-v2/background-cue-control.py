"""Cross-validated coordinate and colour controls for photo background rejection."""
from pathlib import Path
import importlib.util

import torch

spec = importlib.util.spec_from_file_location("background_cv", Path(__file__).with_name("background-gate-cv.py"))
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)
grid = cv.grid


def main():
    torch.set_num_threads(2)
    _, _, _, ids, rgb, clean, mark, masks, partner = grid.transfer_panel(True)
    worlds = sorted(set(ids), key=lambda name: (cv.hashlib.sha256(name.encode()).hexdigest(), name))
    grid.check(len(worlds) == 125, "photo count")
    fold_of = {name: index % 5 for index, name in enumerate(worlds)}
    groups = torch.tensor([fold_of[name] for name in ids])
    grid.check(torch.equal(groups, groups[partner]), "reciprocal fold")
    target = masks.flatten(1).any(1).float()
    cue = (mark.float() - clean.float()).clamp_min(0) / 255
    axis = torch.arange(48, dtype=torch.float32)
    xy = torch.stack(torch.meshgrid(axis, axis, indexing="ij"))
    center = (cue * xy).sum((2, 3), keepdim=True) / cue.sum((2, 3), keepdim=True).clamp_min(1e-6)
    radius = (center - xy).square().sum(1, keepdim=True)
    near = torch.exp(-radius / 32)
    wide = torch.exp(-radius / 180)
    local_rgb = (rgb * near).sum((2, 3), keepdim=True) / near.sum((2, 3), keepdim=True)
    colour = (rgb - local_rgb).abs()
    context = torch.cat((rgb, cue, near, wide, colour), dim=1)
    position = center.flatten(1) / 47
    for seed in (17, 29):
        for arm, values in (("position", position), ("colour", grid.gate_features(context)),
                            ("position_colour", torch.cat((position, grid.gate_features(context)), dim=1))):
            scores = cv.by_fold(values, target, groups, seed)
            pos, neg = scores[target.bool()], scores[~target.bool()]
            auc = (pos[:, None] > neg).float().mean() + .5 * (pos[:, None] == neg).float().mean()
            grid.report(arm=arm, seed=seed, auc=float(auc), present=int((pos > 0).sum()), false=int((neg > 0).sum()))


if __name__ == "__main__":
    main()
