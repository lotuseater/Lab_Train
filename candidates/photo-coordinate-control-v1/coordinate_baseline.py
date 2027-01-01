"""Replicate #517's coordinate-only CPU control and audit literal cue centers."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path

from PIL import Image
import torch
from torch import nn
from torch.nn import functional as F

PIN_517 = "548e186ffba61edfec76847800ac8f25590b29d9"


def rows(path):
    return [json.loads(s) for s in gzip.decompress(path.read_bytes()).splitlines()]


def by_fold(context, target, groups, seed):
    """#517 position arm, with the published seeds, weights and optimizer."""
    scores = torch.empty_like(target)
    for fold in range(5):
        test = groups == fold
        fit = ~test
        assert test.any() and target[test].unique().numel() == 2
        center = context[fit].mean(0)
        scale = context[fit].std(0).clamp_min(1e-4)
        z = (context - center) / scale
        torch.manual_seed(seed)
        gate = nn.Sequential(nn.Linear(z.shape[1], 24), nn.SiLU(), nn.Linear(24, 1))
        opt = torch.optim.AdamW(gate.parameters(), lr=.003)
        sampler = torch.Generator().manual_seed(seed)
        ix = fit.nonzero().flatten()
        for draw in torch.randint(len(ix), (300, 32), generator=sampler):
            sample = ix[draw]
            loss = F.binary_cross_entropy_with_logits(
                gate(z[sample]).flatten(), target[sample], pos_weight=torch.tensor(.30)
            )
            opt.zero_grad()
            loss.backward()
            opt.step()
        with torch.no_grad():
            scores[test] = gate(z[test]).flatten()
    return scores


def summarized(scores, target):
    pos,neg=scores[target.bool()],scores[~target.bool()]
    auc=(pos[:,None]>neg).float().mean()+.5*(pos[:,None]==neg).float().mean()
    return dict(auc=float(auc),present=int((pos>0).sum()),false=int((neg>0).sum()),
                positives=len(pos),negatives=len(neg))


def profile(data, frames, old=False):
    root=data/("train/gap-0" if old else "held")
    prompts=rows(root/"inputs.jsonl.gz")
    gold={r["id"]:r for r in rows(root/"key.jsonl.gz")}
    if old:
        worlds=sorted({r["world"] for r in gold.values()},key=lambda name:(sha256(name.encode()).hexdigest(),name))
        folds={world:i%5 for i,world in enumerate(worlds)}
    axis=torch.arange(48,dtype=torch.float32)
    xy=torch.stack(torch.meshgrid(axis,axis,indexing="ij"))
    cache={}

    def extract(frame, clean):
        pair = (frame,clean)
        if pair not in cache:
            loaded=[]
            for h in pair:
                with Image.open(frames/(h+".png")) as im:
                    rgb=torch.frombuffer(bytearray(im.convert("RGB").tobytes()),dtype=torch.uint8)
                loaded.append(rgb.reshape(448,448,3).permute(2,0,1))
            rgb, ref = [x.float()/255 for x in loaded]
            peak = [(torch.minimum(x[0],x[2])-x[1]).clamp_min(0) for x in (rgb,ref)]
            mark, base = [F.adaptive_max_pool2d(x[None],48).mul(255).round().byte() for x in peak]
            cue=(mark.float()-base.float()).clamp_min(0)/255
            proxy=(cue*xy).sum((1,2))/cue.sum().clamp_min(1e-6)/47
            changed=(loaded[0]!=loaded[1]).any(dim=0).nonzero()
            actual=(changed.min(0).values+changed.max(0).values).float()/2/447
            cache[pair]=(proxy,actual)
        return cache[pair]

    proxy,actual,target,groups=[],[],[],[]
    for row in prompts:
        key=gold[row["id"]]
        slot=(key["requested_ordinal"] if old else key["ordinal"])-1
        p,a=extract(row["frames"][slot],row["frames"][-1])
        proxy.append(p)
        actual.append(a)
        target.append(key["answer"]["status"]=="outlined")
        groups.append(folds[key["world"]] if old else key["fold"])
    target=torch.tensor(target,dtype=torch.float32)
    groups=torch.tensor(groups)
    if not old:
        # For any coordinate-only scoring function the evaluation has a matching
        # negative and positive at every literal center, inside each held fold.
        for fold in range(5):
            coords=torch.stack(actual)[groups==fold]
            labels=target[groups==fold].bool()
            assert sorted(map(tuple,coords[labels].tolist()))==sorted(map(tuple,coords[~labels].tolist()))
    return {label:{str(seed):summarized(by_fold(torch.stack(seq),target,groups,seed),target)
                   for seed in (17,29)}
            for label,seq in (("paper_coordinate_proxy",proxy),("literal_marker_center",actual))}


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("data","frames","reference-data","reference-frames"):
        cli.add_argument(f"--{name}",type=Path,required=True)
    args=cli.parse_args()
    torch.set_num_threads(2)
    out=dict(pinned_517_head=PIN_517, trainable_control="coordinates only; CPU",
             historical_513=profile(args.reference_data,args.reference_frames,True),
             coordinate_held=profile(args.data,args.frames))
    print(json.dumps(out,sort_keys=True,indent=2))
