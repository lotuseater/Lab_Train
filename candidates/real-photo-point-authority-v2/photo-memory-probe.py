"""Train-only photo memory diagnostic. CPU prototype, independent of Native."""
import hashlib
import json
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
        check(len(x["frames"]) == 3, "this probe requires --gap 0")
        # The two marked frames are explicit write events.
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
    def __init__(self, aux):
        super().__init__()
        self.aux = aux
        # Point-conditioned colour similarity and a separately supervised
        # background decision. Both use only the current RGB and recalled cue.
        if self.aux:
            self.presence = nn.Sequential(nn.Linear(9,24), nn.SiLU(), nn.Linear(24,1))
        self.body = nn.Sequential(nn.Conv2d(9 if self.aux else 6,16,3,padding=1), nn.SiLU(),
                                  nn.Conv2d(16,16,3,padding=2,dilation=2), nn.SiLU(),
                                  nn.Conv2d(16,16,3,padding=4,dilation=4), nn.SiLU(),
                                  nn.Conv2d(16,8,3,padding=1), nn.SiLU(), nn.Conv2d(8,1,1))
        axis = torch.arange(SIDE,dtype=torch.float32)
        self.register_buffer("xy",torch.stack(torch.meshgrid(axis,axis,indexing="ij")))

    def forward(self,rgb,ref,memory,order,training_parts=False):
        selected = memory[torch.arange(len(order)),order][:,None]
        cue = (selected.float() - ref.float()).clamp_min(0)/255
        location = (cue*self.xy).sum((2,3),keepdim=True)/cue.sum((2,3),keepdim=True).clamp_min(1e-6)
        d2 = (location-self.xy).square().sum(1,keepdim=True)
        visible = cue.amax((2,3),keepdim=True).gt(.1)
        if not self.aux:
            features = torch.cat([rgb, cue, visible*torch.exp(-d2/32), visible*torch.exp(-d2/180)],1)
            return self.body(features)

        def local(width):
            weight = torch.exp(-d2/width)
            return (weight*rgb).sum((2,3),keepdim=True)/weight.sum((2,3),keepdim=True).clamp_min(1e-6)
        center = local(4)
        diff = (rgb-center).abs()
        context = local(100)
        contrast = (diff*torch.exp(-d2/18)).sum((2,3),keepdim=True)/torch.exp(-d2/18).sum((2,3),keepdim=True).clamp_min(1e-6)
        # Mask out inferred coordinates entirely when memory is unavailable.
        a = torch.cat([center,(context-center).abs(),contrast],1)*visible
        present = self.presence(a.flatten(1)).view(-1,1,1,1)
        features = torch.cat([rgb, cue, visible*torch.exp(-d2/32), visible*torch.exp(-d2/180), diff*visible],1)
        logits = self.body(features)
        if training_parts:
            return logits,present
        return torch.where(present>0,logits,torch.full_like(logits,-20))


def small_panel():
    # Independent static point stress panel. Recreate the visual cue from
    # the task input alone. Gold is loaded separately, only for scoring.
    from PIL import ImageDraw
    import io
    base = ROOT.parents[1]/"real-photo-small-adjacent-v1"/"data"
    manifest = (base/"MANIFEST.json").read_bytes()
    check(hashlib.sha1(b"blob "+str(len(manifest)).encode()+b"\0"+manifest).hexdigest() ==
          "a4a28d9b3cda15a42ec428a6bb2d4ec93237664d", "unexpected #493 manifest blob")
    files = json.loads(manifest)["files"]

    def verified(path):
        data = (base/path).read_bytes()
        check(hashlib.sha256(data).hexdigest() == files[path], path)
        return data

    def rows(name):
        return [json.loads(x) for x in verified(name+".jsonl").splitlines()]

    known = read(ROOT/"sources.jsonl")
    new = rows("sources")
    for key in ("photo_id", "image_sha256"):
        check(not {r[key] for r in known} & {r[key] for r in new}, "source collision")
    owners = lambda data: {r["source_rights"]["creator_profile"].rstrip("/") for r in data}
    check(not owners(known) & owners(new), "creator collision")
    truth = {r["id"]:r for r in rows("train/targets")}
    masks = {r["target_id"]:r for r in rows("train/masks")}
    items = []
    for record in rows("train/inputs"):
        if "-en-" not in record["id"]:
            continue
        image = Image.open(io.BytesIO(verified(record["image"]))).convert("RGB")
        w,h = image.size
        def pixels():
            rgb = torch.frombuffer(bytearray(image.tobytes()),dtype=torch.uint8).reshape(h,w,3).permute(2,0,1).float()/255
            contrast = (torch.minimum(rgb[0],rgb[2])-rgb[1]).clamp_min(0)
            return F.interpolate(rgb[None],size=SIDE,mode="area")[0], F.adaptive_max_pool2d(contrast[None],SIDE).mul(255).round().byte()
        rgb, ref = pixels()
        x,z = (round(v*(n-1)/1000) for v,n in zip(record["anchor"],image.size))
        draw = ImageDraw.Draw(image)
        for r,color in [(8,"black"),(6,"white"),(4,"magenta")]:
            draw.ellipse((x-r,z-r,x+r,z+r), outline=color,width=2)
        mark = pixels()[1]
        label = truth[record["id"]]
        gold = torch.zeros((h,w),dtype=torch.bool)
        if label["target_id"] is not None:
            mask = Image.open(io.BytesIO(verified(masks[label["target_id"]]["mask"]))).convert("L")
            gold = torch.frombuffer(bytearray(mask.tobytes()),dtype=torch.uint8).reshape(h,w).bool()
        items.append((rgb,ref,mark,gold,label["photo_id"]))
    check(len(items)==39, "static cases")
    rgb,ref,marks,gold,ids = zip(*items)
    return torch.stack(rgb),torch.stack(ref),torch.stack(marks),gold,ids


def stress(model,panel,seed,enabled):
    rgb,ref,marks,gold,ids = panel
    state = torch.cat((marks,torch.zeros_like(marks)),1)
    order = torch.zeros(len(ids),dtype=torch.long)
    if not enabled:
        state.zero_()
    arms = {"own" if enabled else "off":model(rgb,ref,state,order)>0}
    if enabled:
        # Replace the final RGB input only, preserving the exact same cue extraction.
        other = [next(j for j in [(i+k)%len(ids) for k in range(1,len(ids))] if ids[j]!=photo)
                 for i,photo in enumerate(ids)]
        arms["wrong_rgb"] = model(rgb[other],ref,state,order)>0
        cue = (marks.float()-ref.float()).clamp_min(0)/255
        loc = (cue*model.xy).sum((2,3),keepdim=True)/cue.sum((2,3),keepdim=True).clamp_min(1e-6)
        d2 = (loc-model.xy).square().sum(1,keepdim=True)
        # Fixed disks bracket the area of a small object. No fit on this panel.
        for r in (4,8):
            arms["disk"+str(r)] = (d2 <= r*r) & (cue.amax((2,3),keepdim=True)>.1)
    for arm, output in arms.items():
        print(json.dumps(dict(panel="493",seed=seed,arm=arm,**static_metrics(output,gold,ids))))


def static_metrics(output, gold, ids):
    def boundary(x):
        padded = F.pad(x,(1,1,1,1),value=False)
        return x & ~(padded[:-2,1:-1] & padded[2:,1:-1] & padded[1:-1,:-2] & padded[1:-1,2:])
    def near(x):
        padded = F.pad(x,(3,3,3,3),value=False)
        mask = torch.zeros_like(x)
        for dx in range(-3,4):
            for dy in range(-3,4):
                if dx*dx+dy*dy<=9:
                    mask |= padded[3+dy:3+dy+x.shape[0],3+dx:3+dx+x.shape[1]]
        return mask
    results = []
    for i,mask in enumerate(gold):
        pred = F.interpolate(output[i:i+1].float(),size=mask.shape,mode="nearest-exact")[0,0].bool()
        entry = {"photo":ids[i],"pixels":int(pred.sum())}
        if mask.any():
            a,b = boundary(pred),boundary(mask)
            p = float((a & near(b)).sum()/a.sum().clamp_min(1))
            r = float((b & near(a)).sum()/b.sum().clamp_min(1))
            entry.update(iou=float((pred&mask).sum()/(pred|mask).sum()),
                         small=float(mask.float().mean())<.05,spill=int((pred&~mask).sum()),
                         f1=float(2*p*r/max(1e-9,p+r)))
        results.append(entry)
    pos = [x for x in results if "iou" in x]
    small = [x for x in pos if x["small"]]
    check(len(pos)==28 and len(small)==21,"area cohort")
    return dict(mean_iou=statistics.mean(x["iou"] for x in pos),
        small_iou=statistics.mean(x["iou"] for x in small),small_f1=statistics.mean(x["f1"] for x in small),
        mean_spill=statistics.mean(x["spill"] for x in pos),
        false_selection=sum(x["pixels"]>0 for x in results if "iou" not in x),rows=results)


def main(folder, aux):
    panel = small_panel()
    rgb,ref,mem,order,y,photos,ids,donor,train,dev = prepare(folder)
    fit = torch.tensor([i for i,p in enumerate(photos) if p in train])
    test = torch.tensor([i for i,p in enumerate(photos) if p in dev])
    check(not set(fit.tolist()) & set(test.tolist()), "split")
    zero = torch.zeros_like(mem)
    cases = {"own":mem, "absent":zero, "swap":mem[donor], "sham":mem.clone()}
    unique = sorted(set(ids[i] for i in test.tolist()))
    print(json.dumps(dict(variant="aux" if aux else "base",train=len(train),dev=len(dev),train_rows=len(fit),dev_rows=len(test),
                          memory_bytes=mem[0].numel(),dev_targets_bilingual=len(unique))))
    for seed in (17,29):
        draws = fit[torch.randint(len(fit),(300,8),generator=torch.Generator().manual_seed(seed))]
        for enabled in (False,True):
            torch.manual_seed(seed)
            model = Decoder(aux)
            opt = torch.optim.AdamW(model.parameters(),lr=.003)
            start = time.perf_counter()
            for idx in draws:
                if aux:
                    pred,present = model(rgb[idx],ref[idx],(mem if enabled else zero)[idx],order[idx],True)
                    target = y[idx]
                    foreground = target.flatten(1).any(1).float()
                    classification = F.binary_cross_entropy_with_logits(present.flatten(),foreground,
                        pos_weight=torch.tensor(0.30))
                    bce = F.binary_cross_entropy_with_logits(pred,target,reduction="none").mean((1,2,3))
                    area = target.mean((1,2,3)).clamp_min(.01)
                    prob = pred.sigmoid()
                    dice = (2*(prob*target).sum((1,2,3))+1)/((prob+target).sum((1,2,3))+1)
                    loss = ((bce/area.sqrt()+1-dice)*foreground).sum()/foreground.sum().clamp_min(1) + classification
                else:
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
                stress(model,panel,seed,enabled)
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
    check(len(sys.argv)==3 and sys.argv[2] in ("base","aux"), "expected PHOTO_DIRECTORY base|aux")
    main(Path(sys.argv[1]), sys.argv[2] == "aux")
