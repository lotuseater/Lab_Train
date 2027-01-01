"""Train-only photo memory diagnostic. CPU prototype, independent of Native."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import time

from PIL import Image
import torch
from torch import nn
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parent / "data"
DEV = {"cats", "farm-animals"}
SIDE = 48
torch.set_num_threads(2)
torch.use_deterministic_algorithms(True)


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def check(ok, why):
    if not ok:
        raise ValueError(why)


def prepare(folder):
    sources = {r["photo_id"]: r for r in read(ROOT/"sources.jsonl") if r["split"] == "train"}
    check(len(sources) == 33, "unexpected source set")
    train = {k for k, r in sources.items() if r["family"] not in DEV}
    dev = set(sources) - train
    check(len(dev) == 8 and not {sources[k]["author_bucket"] for k in train} &
          {sources[k]["author_bucket"] for k in dev}, "development split overlap")
    cache = {}

    def frame(key, size):
        if key not in cache:
            with Image.open(folder/"frames"/(key + ".png")) as im:
                check(hashlib.sha256(im.tobytes()).hexdigest() == key, "frame mismatch")
                w, h = size
                check(max(size) == 448 and im.size == (448, 448), "letterbox")
                left, top = round((448-w)/2), round((448-h)/2)
                raw = im.crop((left, top, left+w, top+h)).tobytes()
            rgb = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(h,w,3).permute(2,0,1).float()/255
            # Fixed marker-aware observation. No coordinates or gold shapes are consumed.
            contrast = (torch.minimum(rgb[0],rgb[2])-rgb[1]).clamp_min(0)
            cue = F.adaptive_max_pool2d(contrast[None], SIDE).mul(255).round().byte()
            cache[key] = (F.interpolate(rgb[None],size=SIDE,mode="area")[0], cue)
        return cache[key]

    records = []
    pairs = {}
    inputs = read(folder/"inputs.jsonl")
    targets = read(folder/"targets.jsonl")
    for x, y in zip(inputs, targets, strict=True):
        # The first two marked frames are explicit write events. Discard the
        # intervening list entirely, including distractors from other folds.
        first, second, final = x["frames"][0], x["frames"][1], x["frames"][-1]
        size = sources[y["source"]]["size"]
        memory = torch.cat([frame(key,size)[1] for key in (first, second)])
        rgb, ref = frame(final,size)
        q = x["question"]
        one = "first marked" in q or "першому" in q
        two = "second marked" in q or "другому" in q
        check(one != two, "ordinal")
        answer = y["answer"]
        bits = [i % 2 for i,n in enumerate(answer.get("runs", [SIDE**2])) for _ in range(n)]
        mask = torch.tensor(bits, dtype=torch.float32).view(1,SIDE,SIDE)
        pairs.setdefault(y["pair"], []).append(len(records))
        records.append((rgb, ref, memory, int(two), mask, y["source"], y["target_row"]))
    check(len(records) == 504 and len(pairs) == 252, "episode count")
    rgb, ref, memory, order, masks, photos, ids = zip(*records)
    memory = torch.stack(memory)
    order = torch.tensor(order)
    masks = torch.stack(masks)
    rgb = torch.stack(rgb)
    ref = torch.stack(ref)
    donors = torch.empty(len(records),dtype=torch.long)
    for i,j in pairs.values():
        check(torch.equal(rgb[i],rgb[j]) and order[i] == order[j] and
              torch.equal(memory[i], memory[j].flip(0)) and
              not torch.equal(masks[i],masks[j]), "invalid order pair")
        donors[i], donors[j] = j,i
    return rgb,ref,memory,order,masks,photos,ids,donors,train,dev


class Decoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.body = nn.Sequential(nn.Conv2d(6,16,3,padding=1), nn.SiLU(),
                                  nn.Conv2d(16,16,3,padding=2,dilation=2), nn.SiLU(),
                                  nn.Conv2d(16,16,3,padding=4,dilation=4), nn.SiLU(),
                                  nn.Conv2d(16,8,3,padding=1), nn.SiLU(), nn.Conv2d(8,1,1))
        axis = torch.arange(SIDE,dtype=torch.float32)
        self.register_buffer("xy",torch.stack(torch.meshgrid(axis,axis,indexing="ij")))

    def forward(self,rgb,ref,memory,order):
        selected = memory[torch.arange(len(order)),order][:,None]
        cue = (selected.float() - ref.float()).clamp_min(0)/255
        location = (cue*self.xy).sum((2,3),keepdim=True)/cue.sum((2,3),keepdim=True).clamp_min(1e-6)
        d2 = (location-self.xy).square().sum(1,keepdim=True)
        visible = cue.amax((2,3),keepdim=True).gt(.1)
        features = torch.cat([rgb, cue, visible*torch.exp(-d2/32), visible*torch.exp(-d2/180)],1)
        return self.body(features)


def main(folder):
    rgb,ref,mem,order,y,photos,ids,donor,train,dev = prepare(folder)
    fit = torch.tensor([i for i,p in enumerate(photos) if p in train])
    test = torch.tensor([i for i,p in enumerate(photos) if p in dev])
    check(not set(fit.tolist()) & set(test.tolist()), "split")
    zero = torch.zeros_like(mem)
    cases = {"own":mem, "absent":zero, "swap":mem[donor], "sham":mem.clone()}
    unique = sorted(set(ids[i] for i in test.tolist()))
    print(json.dumps(dict(train=len(train),dev=len(dev),train_rows=len(fit),dev_rows=len(test),
                          memory_bytes=mem[0].numel(),dev_targets_bilingual=len(unique))))
    for seed in (17,29):
        draws = fit[torch.randint(len(fit),(300,8),generator=torch.Generator().manual_seed(seed))]
        for enabled in (False,True):
            torch.manual_seed(seed)
            model = Decoder()
            opt = torch.optim.AdamW(model.parameters(),lr=.003)
            start = time.perf_counter()
            for idx in draws:
                pred = model(rgb[idx],ref[idx],(mem if enabled else zero)[idx],order[idx])
                target = y[idx]
                bce = F.binary_cross_entropy_with_logits(pred,target,pos_weight=torch.tensor(4.))
                prob = pred.sigmoid()
                dice = (2*(prob*target).sum((1,2,3))+1)/((prob+target).sum((1,2,3))+1)
                loss = bce + 1-dice.mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
            elapsed = time.perf_counter()-start
            model.eval()
            check(torch.isfinite(loss).item(),"nonfinite")
            with torch.no_grad():
                outputs = {}
                for key,state in (cases.items() if enabled else [("off",zero)]):
                    t = time.perf_counter()
                    logits = model(rgb[test],ref[test],state[test],order[test])
                    ms = 1000*(time.perf_counter()-t)/len(test)
                    outputs[key] = logits
                    if key == "sham":
                        check(torch.equal(outputs["own"],logits),"clone differs")
                    pred = logits > 0
                    gold = y[test].bool()
                    def iou(mask):
                        return (pred & mask).sum((1,2,3))/(pred | mask).sum((1,2,3)).clamp_min(1)
                    score = iou(gold)
                    alt = iou(y[donor[test]].bool())
                    present = gold.flatten(1).any(1)
                    drawn = pred.flatten(1).any(1)
                    good = torch.where(present,(score>=.5)&(score>alt),~drawn)
                    inverse = {i:j for j,i in enumerate(test.tolist())}
                    paired = [int(good[j] and good[inverse[int(donor[i])]]) for j,i in enumerate(test.tolist()) if i<int(donor[i])]
                    by_photo = {}
                    for photo in sorted(dev):
                        rows = [j for j,i in enumerate(test.tolist()) if photos[i]==photo and present[j]]
                        by_photo[photo] = round(float(score[rows].mean()),6)
                    print(json.dumps(dict(seed=seed,arm=key,params=sum(p.numel() for p in model.parameters()),
                        seconds=round(elapsed,3),decoder_ms=round(ms,4),photo_iou=by_photo,
                        macro=round(statistics.mean(by_photo.values()),6),positive_rows=int(present.sum()),
                        correct_positive=int(good[present].sum()),false_selection=int(drawn[~present].sum()),
                        background_rows=int((~present).sum()),pairs=len(paired),both_correct=sum(paired),
                        mean_donor_iou=round(float(alt[y[donor[test]].flatten(1).any(1)].mean()),6))))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
