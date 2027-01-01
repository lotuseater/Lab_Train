"""Frozen patch evidence and independent presence decisions on public train data."""
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import statistics
import sys
import time

from huggingface_hub import hf_hub_download
from PIL import Image
import torch
from torch import nn
from torch.nn import functional as F
from transformers import Dinov2Model

spec = importlib.util.spec_from_file_location("probe", Path(__file__).with_name("photo-memory-probe.py"))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
check = probe.check
REV = "ed25f3a31f01632728cabb09d1542f84ab7b0056"
MODEL = "facebook/dinov2-small"
BLOCKS = (4, 8, 12)


def report(**record):
    print(json.dumps(record, sort_keys=True), flush=True)


@torch.no_grad()
def encode(photos, static):
    """Only the original unmarked photo enters the tower, once per source."""
    paths = {}
    for file in ("config.json", "model.safetensors"):
        paths[file] = Path(hf_hub_download(MODEL, file, revision=REV))
    tower = Dinov2Model.from_pretrained(str(paths["config.json"].parent),
                                       local_files_only=True, use_safetensors=True).eval().requires_grad_(False)
    cache = {}
    start = time.perf_counter()
    for dataset, names in [(probe.ROOT,photos),
                           (probe.ROOT.parents[1]/"real-photo-small-adjacent-v1"/"data",static)]:
        manifest = json.loads((dataset/"MANIFEST.json").read_bytes())["files"]
        for name in sorted(set(names)):
            rel = "train/images/" + name + ".png"
            path = dataset/rel
            check(name not in cache and hashlib.sha256(path.read_bytes()).hexdigest()==manifest[rel],"source")
            with Image.open(path) as im:
                image = im.convert("RGB").resize((448,448),Image.Resampling.BICUBIC)
            pixel = torch.frombuffer(bytearray(image.tobytes()),dtype=torch.uint8).view(448,448,3).float()/255
            pixel = (pixel-torch.tensor([.485,.456,.406]))/torch.tensor([.229,.224,.225])
            states = tower(pixel.permute(2,0,1)[None],output_hidden_states=True).hidden_states
            patches = torch.stack([states[i][0,1:] for i in BLOCKS])
            check(patches.shape==(3,1024,384) and torch.isfinite(patches).all(),"patches")
            cache[name] = F.normalize(patches,dim=-1)
    check(len(cache)==47,"fold overlap")
    report(encoder=MODEL, revision=REV, photos=len(cache), seconds=time.perf_counter()-start,
           bytes_per_photo=cache[names[0]].numel()*4,
           hashes={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in paths.items()})
    return cache


def features(rgb,ref,marks,names,cache,wrong=False):
    """Order routing already chose a map. Recover the point without annotation."""
    cue = (marks.float()-ref.float()).clamp_min(0)/255
    axis = torch.arange(48,dtype=torch.float32)
    xy = torch.stack(torch.meshgrid(axis,axis,indexing="ij"))
    center = (cue*xy).sum((2,3),keepdim=True)/cue.sum((2,3),keepdim=True).clamp_min(1e-6)
    visible = cue.amax((2,3),keepdim=True)>.1
    radius = (center-xy).square().sum(1,keepdim=True)
    def local(tensor,scale):
        weights = torch.exp(-radius/scale)
        return (tensor*weights).sum((2,3),keepdim=True)/weights.sum((2,3),keepdim=True).clamp_min(1e-6)
    diff = (rgb-local(rgb,4)).abs()*visible
    unique = sorted(set(names))
    other = dict(zip(unique,unique[1:]+unique[:1]))
    maps = []
    for i,name in enumerate(names):
        patches = cache[other[name] if wrong else name]
        pos = (center[i].flatten().flip(0)+.5)/24-1
        reference = F.grid_sample(patches.transpose(1,2).reshape(3,384,32,32),
                                  pos.view(1,1,1,2).expand(3,-1,-1,-1),
                                  padding_mode="border",align_corners=False)
        sim = torch.bmm(patches,F.normalize(reference.flatten(2),dim=1))
        maps.append(sim.view(3,32,32))
    affinity = F.interpolate(torch.stack(maps),size=48,mode="bilinear",align_corners=False)*visible
    return torch.cat((rgb,cue,visible*torch.exp(-radius/32),visible*torch.exp(-radius/180),diff,affinity),1)


def route(x,colour,vit):
    z = x.clone()
    if not colour:
        z[:,6:9] = 0
    if not vit:
        z[:,9:] = 0
    return z


def gate_features(x):
    w = x[:,4:5]
    avg = lambda a: (x*a).mean((2,3))/a.mean((2,3)).clamp_min(1e-6)
    return torch.cat([avg(w),avg(x[:,5:6]),x.mean((2,3))],1)


def train(x,y,draws,area,seed):
    # Same initial weights, batch indices, architecture and joint dose for all masks.
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Conv2d(12,16,3,padding=1),nn.SiLU(),
                         nn.Conv2d(16,16,3,padding=2,dilation=2),nn.SiLU(),
                         nn.Conv2d(16,16,3,padding=4,dilation=4),nn.SiLU(),
                         nn.Conv2d(16,8,3,padding=1),nn.SiLU(),nn.Conv2d(8,1,1))
    gate = nn.Sequential(nn.Linear(36,24),nn.SiLU(),nn.Linear(24,1))
    opt = torch.optim.AdamW([*head.parameters(),*gate.parameters()],lr=.003)
    context = gate_features(x)
    for ix in draws:
        pred = head(x[ix])
        gold = y[ix]
        present = gold.flatten(1).any(1).float()
        classification = F.binary_cross_entropy_with_logits(gate(context[ix]).flatten(),present,
                                                           pos_weight=torch.tensor(.30))
        bce = F.binary_cross_entropy_with_logits(pred,gold,reduction="none").mean((1,2,3))
        if area:
            bce = bce/gold.mean((1,2,3)).clamp_min(.01).sqrt()
        p = pred.sigmoid()
        dice = (2*(p*gold).sum((1,2,3))+1)/((p+gold).sum((1,2,3))+1)
        loss = ((bce+1-dice)*present).sum()/present.sum().clamp_min(1)+classification
        opt.zero_grad()
        loss.backward()
        opt.step()
    check(torch.isfinite(loss),"loss")
    return head.eval(),gate.eval()


def ordered(pred,gold,donor,names):
    def overlap(y):
        return (pred&y).sum((1,2,3))/(pred|y).sum((1,2,3)).clamp_min(1)
    iou = overlap(gold)
    positive = gold.flatten(1).any(1)
    selected = pred.flatten(1).any(1)
    good = torch.where(positive,(iou>=.5)&(iou>overlap(gold[donor])),~selected)
    scores = {k:float(iou[[i for i,n in enumerate(names) if n==k and positive[i]]].mean())
              for k in sorted(set(names))}
    return dict(macro=statistics.mean(scores.values()),by_photo=scores,
                both=int((good&good[donor]).sum())//2,false=int(selected[~positive].sum()),
                correct=int(good[positive].sum()))


def main(folder):
    rgb,ref,mem,order,y,names,_,donor,fit,dev = probe.prepare(folder)
    srgb,sref,smark,sgold,snames = probe.small_panel()
    cache = encode(names,snames)
    train_ids = torch.tensor([i for i,n in enumerate(names) if n in fit])
    test = torch.tensor([i for i,n in enumerate(names) if n in dev])
    tn = [names[i] for i in test.tolist()]
    inverse = {int(k):j for j,k in enumerate(test)}
    swap = torch.tensor([inverse[int(donor[k])] for k in test])
    cue = mem[torch.arange(len(mem)),order][:,None]
    x = features(rgb,ref,cue,names,cache)
    own = x[test]
    empty = features(rgb[test],ref[test],torch.zeros_like(cue[test]),tn,cache)
    wrong = features(rgb[test],ref[test],cue[test],tn,cache,True)
    static = features(srgb,sref,smark,snames,cache)
    static_wrong = features(srgb,sref,smark,snames,cache,True)
    gold = y[test].bool()
    check(torch.equal(own[:,:9],wrong[:,:9]) and torch.equal(static[:,:9],static_wrong[:,:9]),"cue drift")
    check(torch.equal(own[:,:3],own[swap,:3]) and not torch.equal(own[:,3],own[swap,3]),"swap drift")
    for seed in (17,29):
        draws = train_ids[torch.randint(len(train_ids),(300,8),generator=torch.Generator().manual_seed(seed))]
        for colour,vit,area in itertools.product((False,True),repeat=3):
            start = time.perf_counter()
            head,gate = train(route(x,colour,vit),y,draws,area,seed)
            seconds = time.perf_counter()-start
            with torch.no_grad():
                def decode(inputs):
                    z = route(inputs,colour,vit)
                    raw = head(z)>0
                    return raw,raw & (gate(gate_features(z))>0).view(-1,1,1,1)
                arms = {key:decode(value) for key,value in
                        dict(own=own,absent=empty,swap=own[swap],wrong=wrong).items()}
                check(all(torch.equal(a,b) for a,b in zip(arms["own"],decode(own.clone()))),"sham")
                for key,data in [("static",static),("static_wrong",static_wrong)]:
                    arms[key] = decode(data)
                for i in (0,1):
                    summary = {key:ordered(arms[key][i],gold,swap,tn)
                               for key in ("own","absent","swap","wrong")}
                    for key in ("static","static_wrong"):
                        score = probe.static_metrics(arms[key][i],sgold,snames)
                        score.pop("rows")
                        summary[key] = score
                    if not vit:
                        check(summary["own"]==summary["wrong"] and summary["static"]==summary["static_wrong"],"negative control")
                    report(seed=seed, colour=colour,vit=vit,area=area,gate=bool(i),seconds=seconds,**summary)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
