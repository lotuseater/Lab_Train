"""Photo-disjoint cross-validation of background rejection on #513."""
import hashlib
import importlib.util
from pathlib import Path
import sys

import torch
from torch import nn
from torch.nn import functional as F

spec = importlib.util.spec_from_file_location(
    "patch_grid", Path(__file__).with_name("patch-memory-ablation.py")
)
grid = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grid)


def local_evidence(features, mask_logits):
    near, wide = features[:, 4:5], features[:, 5:6]

    def mean(value, weights):
        return (value * weights).sum((2, 3)) / weights.sum((2, 3)).clamp_min(1e-6)

    probability = mask_logits.sigmoid()
    affinity = features[:, 9:12]
    return torch.cat((
        mean(affinity, near) - mean(affinity, wide),
        mean(probability, near), mean(probability, wide),
        probability.mean((2, 3)), probability.amax((2, 3)),
        (mask_logits > 0).float().mean((2, 3)),
    ), dim=1)


def by_fold(context, target, groups, seed, external=None):
    scores = torch.empty_like(target)
    external_scores = []
    for fold in range(5):
        test = groups == fold
        fit = ~test
        grid.check(test.any() and target[test].unique().numel() == 2, "fold coverage")
        center = context[fit].mean(0)
        scale = context[fit].std(0).clamp_min(1e-4)
        z = (context - center) / scale
        torch.manual_seed(seed)
        gate = nn.Sequential(nn.Linear(z.shape[1], 24), nn.SiLU(), nn.Linear(24, 1))
        opt = torch.optim.AdamW(gate.parameters(), lr=.003)
        sampler = torch.Generator().manual_seed(seed)
        ix = fit.nonzero().flatten()
        for draw in torch.randint(len(ix), (300, 32), generator=sampler):
            rows = ix[draw]
            loss = F.binary_cross_entropy_with_logits(
                gate(z[rows]).flatten(), target[rows], pos_weight=torch.tensor(.30)
            )
            opt.zero_grad()
            loss.backward()
            opt.step()
        with torch.no_grad():
            scores[test] = gate(z[test]).flatten()
            if external is not None:
                external_scores.append(gate((external - center) / scale).flatten())
    return scores if external is None else (scores, torch.stack(external_scores))


def main(folder, encoder):
    torch.set_num_threads(2)
    rgb, ref, mem, order, gold, names, _, _, fit, _ = grid.probe.prepare(folder)
    _, _, _, _, static_names = grid.probe.small_panel()
    paths, images, packet, ids, photos, clean, mark, masks, partner = grid.transfer_panel(True)
    bank = grid.encode(names, static_names, paths, images, packet, encoder)["fine28"]
    cue = mem[torch.arange(len(mem)), order][:, None]
    x = grid.features(rgb, ref, cue, names, bank)
    transfer = grid.features(photos, clean, mark, ids, bank)
    # Creator and photo are one-to-one in #513. All eight rows for a photo share a fold.
    worlds = sorted(set(ids), key=lambda name: (hashlib.sha256(name.encode()).hexdigest(), name))
    grid.check(len(worlds) == 125, "photo count")
    fold_of = {name: index % 5 for index, name in enumerate(worlds)}
    groups = torch.tensor([fold_of[name] for name in ids])
    grid.check(torch.equal(groups, groups[partner]), "reciprocal fold")
    target = masks.flatten(1).any(1).float()
    train_rows = torch.tensor([i for i, name in enumerate(names) if name in fit])
    context = grid.gate_features(transfer)
    for seed in (17, 29):
        draw = torch.randint(len(train_rows), (300, 8), generator=torch.Generator().manual_seed(seed))
        head, gate = grid.train(x, gold, train_rows[draw], False, seed)
        with torch.no_grad():
            logits = head(transfer)
            scores = {"original": gate(context).flatten()}
            evidence = torch.cat((context, local_evidence(transfer, logits)), dim=1)
        for label, values in (("refit", context), ("refit_local", evidence)):
            scores[label] = by_fold(values, target, groups, seed)
        for label, values in scores.items():
            result = grid.ordered((logits > 0) & (values > 0).view(-1, 1, 1, 1), masks, partner, ids)
            del result["by_photo"]
            positive, negative = values[target.bool()], values[~target.bool()]
            auc = (positive[:, None] > negative).float().mean() + .5 * (positive[:, None] == negative).float().mean()
            grid.report(encoder=encoder, seed=seed, arm=label, auc=float(auc), **result)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
