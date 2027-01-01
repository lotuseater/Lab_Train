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
import qwen_photo_visibility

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
def encode(photos, static, extra, frames, packet, encoder):
    paths_by_photo = dict(extra)
    for dataset, names in [(probe.ROOT,photos),
                           (probe.ROOT.parents[1]/"real-photo-small-adjacent-v1"/"data",static)]:
        manifest = json.loads((dataset/"MANIFEST.json").read_bytes())["files"]
        for name in sorted(set(names)):
            rel = "train/images/" + name + ".png"
            path = dataset/rel
            check(name not in paths_by_photo and hashlib.sha256(path.read_bytes()).hexdigest()==manifest[rel],"source")
            paths_by_photo[name] = path
    check(len(paths_by_photo)==47+len(extra),"source count")
    if encoder.endswith("-grid"):
        return grid_caches(paths_by_photo,encoder)
    if encoder=="qwen":
        return qwen_photo_visibility.encode(paths_by_photo,frames,packet)
    paths = {}
    for file in ("config.json", "model.safetensors"):
        paths[file] = Path(hf_hub_download(MODEL, file, revision=REV))
    tower = Dinov2Model.from_pretrained(str(paths["config.json"].parent),
                                       local_files_only=True, use_safetensors=True).eval().requires_grad_(False)
    cache = {}
    start = time.perf_counter()
    for name,path in paths_by_photo.items():
        with Image.open(path) as im:
            image = im.convert("RGB").resize((448,448),Image.Resampling.BICUBIC)
        pixel = torch.frombuffer(bytearray(image.tobytes()),dtype=torch.uint8).view(448,448,3).float()/255
        pixel = (pixel-torch.tensor([.485,.456,.406]))/torch.tensor([.229,.224,.225])
        states = tower(pixel.permute(2,0,1)[None],output_hidden_states=True).hidden_states
        patches = torch.stack([states[i][0,1:] for i in BLOCKS])
        check(patches.shape==(3,1024,384) and torch.isfinite(patches).all(),"patches")
        cache[name] = F.normalize(patches,dim=-1)
    check(len(cache)==47+len(extra),"fold overlap")
    report(encoder=MODEL, revision=REV, photos=len(cache), seconds=time.perf_counter()-start,
           bytes_per_photo=cache[name].numel()*4,
           hashes={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in paths.items()})
    return cache


def spatial_rows(grouped):
    # Qwen processor order is [group_y,group_x,within_y,within_x].
    return grouped.reshape(14,14,2,2,-1).permute(0,2,1,3,4).reshape(784,-1)


def grid_caches(paths,encoder):
    """Two resolutions of the same block outputs. Do not normalize before pooling."""
    qwen = encoder=="qwen-grid"
    if qwen:
        proc,tower,_,_ = qwen_photo_visibility.load()
        tower.float()  # Avoid emulated BF16 matmul on CPU.
        # Verify order against an actual processor call with 784 distinct tiles.
        import numpy as np
        pixels = np.zeros((448,448,3),dtype=np.uint8)
        for i in range(784):
            y,x = divmod(i,28)
            pixels[16*y:16*y+16,16*x:16*x+16] = [i%256,i//256,0]
        batch = proc.image_processor(images=[Image.fromarray(pixels)],return_tensors="pt")
        flat = spatial_rows(batch["pixel_values"]).reshape(784,3,2,16,16)
        check(len(torch.unique(flat[:,0,0,0,0]))==256 and len(torch.unique(flat[:,1,0,0,0]))==4,"processor channels")
        for channel,values in enumerate([torch.arange(784)%256,torch.arange(784)//256]):
            _,rank = torch.unique(flat[:,channel,0,0,0],sorted=True,return_inverse=True)
            check(torch.equal(rank,values),"processor spatial row order")
    else:
        tower = Dinov2Model.from_pretrained(MODEL,revision=REV,use_safetensors=True).eval().requires_grad_(False)
    fine,coarse,legacy = {},{},{}
    start = time.perf_counter()
    for name,path in paths.items():
        with Image.open(path) as im:
            size = 448 if qwen else 392
            image = im.convert("RGB").resize((size,size),Image.Resampling.BICUBIC)
        with torch.no_grad():
            if qwen:
                b = proc.image_processor(images=[image],return_tensors="pt")
                check(b["image_grid_thw"].tolist()==[[1,28,28]],"grid")
                trace = []
                handles = [tower.blocks[i].register_forward_hook(
                    lambda m,a,x:trace.append(x.float())) for i in (7,15,23)]
                try:
                    result = tower(b["pixel_values"].to(torch.float32),grid_thw=b["image_grid_thw"])
                finally:
                    for h in handles:
                        h.remove()
                check(len(trace)==3 and torch.equal(trace[2],result.last_hidden_state.float()),"block taps")
                high = torch.stack([spatial_rows(x) for x in trace])
                low = torch.stack([x.reshape(196,4,-1).mean(1) for x in trace])
                legacy[name] = F.normalize(torch.stack([F.pad(x,(0,1024)) for x in low[:2]]+
                                                       [result.pooler_output.float()]),dim=-1)
            else:
                pixel = torch.frombuffer(bytearray(image.tobytes()),dtype=torch.uint8).view(size,size,3).float()/255
                pixel = (pixel-torch.tensor([.485,.456,.406]))/torch.tensor([.229,.224,.225])
                states = tower(pixel.permute(2,0,1)[None],output_hidden_states=True).hidden_states
                high = torch.stack([states[i][0,1:] for i in BLOCKS])
            pooled = high.reshape(3,14,2,14,2,-1).mean((2,4)).reshape(3,196,-1)
            check(high.shape[1]==784 and torch.isfinite(high).all(),"invalid fine features")
            if qwen:
                check(torch.allclose(pooled,low,rtol=1e-5,atol=1e-5),"wrong patch groups")
            fine[name] = F.normalize(high,dim=-1)
            coarse[name] = F.normalize(pooled,dim=-1)
    report(encoder=encoder,photos=len(paths),seconds=time.perf_counter()-start,
           fine_bytes=high.numel()*4,coarse_bytes=pooled.numel()*4)
    return {"fine28":fine,"coarse14":coarse,**({"merged14":legacy} if qwen else {})}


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
        side = int(patches.shape[1]**.5)
        pos = (center[i].flatten().flip(0)+.5)/24-1
        reference = F.grid_sample(patches.transpose(1,2).reshape(3,-1,side,side),
                                  pos.view(1,1,1,2).expand(3,-1,-1,-1),
                                  padding_mode="border",align_corners=False)
        sim = torch.bmm(patches,F.normalize(reference.flatten(2),dim=1))
        maps.append(sim.view(3,side,side))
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


def train(x,y,draws,area,seed,*,soft_targets=None):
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
        mask_loss = bce + 1 - dice
        if soft_targets is not None:
            soft = F.binary_cross_entropy_with_logits(pred,soft_targets[ix],reduction="none").mean((1,2,3))
            mask_loss = mask_loss + .35 * soft
        loss = (mask_loss*present).sum()/present.sum().clamp_min(1)+classification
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


def transfer_panel(diverse=False):
    """Resolve #501 or #513 train packets. Join labels separately after frame lookup."""
    import gzip
    home = probe.ROOT.parents[1]/"independent-photo-history-v1"
    builder_path = home/"build_sequences.py"
    pin = "7362b3735eb35fdb2505a6be0ce70661b6c8948df835c48bec8d5c51f1853228"
    if diverse:
        home = home.parent/"photo-history-diverse-v1"
        pin = "5e02973d05923981f01ae7de6fd11a8f24b8380b13895f049d3bcc3fd4935ee1"
    data = home/"data"
    assets = home/"assets"
    manifest = json.loads((data/"MANIFEST.json").read_bytes())
    raw = (assets/"MANIFEST.json").read_bytes()
    check(hashlib.sha256(raw).hexdigest()==manifest["asset_manifest_sha256"]==pin,"asset manifest")
    inventory = json.loads(raw)["files"]
    def asset(key):
        path = assets/key
        check(hashlib.sha256(path.read_bytes()).hexdigest()==inventory[key],key)
        return path
    def packet(field,gap=0):
        key = f"train/gap-{gap}/"+field+".jsonl.gz"
        content = (data/key).read_bytes()
        check(hashlib.sha256(content).hexdigest()==manifest["files"][key]["sha256"],field)
        return {r["id"]:r for r in map(json.loads,gzip.decompress(content).splitlines())}
    source = [r for r in probe.read(asset("sources.jsonl")) if r["split"]=="train"]
    marks = probe.read(asset("masks.jsonl"))
    bp = importlib.util.spec_from_file_location("builder",builder_path)
    builder = importlib.util.module_from_spec(bp)
    bp.loader.exec_module(builder)
    frames, paths, images = {}, {}, {}
    def register(im,p):
        key = hashlib.sha256(im.tobytes()).hexdigest()
        rgb = torch.frombuffer(bytearray(im.tobytes()),dtype=torch.uint8).view(448,448,3).permute(2,0,1).float()/255
        strength = (torch.minimum(rgb[0],rgb[2])-rgb[1]).clamp_min(0)
        images[key] = im
        frames[key] = (p,F.interpolate(rgb[None],size=48,mode="area")[0],
                       F.adaptive_max_pool2d(strength[None],48).mul(255).round().byte())
    for r in source:
        p = r["photo_id"]
        paths[p] = asset(r["image"])
        with Image.open(paths[p]) as frame:
            image = frame.convert("RGB")
        register(image,p)
        points = [m["anchor"] for m in marks if m["photo_id"]==p]
        if r.get("background"):
            points.append(r["background"]["anchor"])
        for point in points:
            for alternate in [False,True]:
                register(builder.marker(image,point,alternate),p)
    rows,controls,keys = packet("inputs"),packet("controls"),packet("key")
    check(rows.keys()==controls.keys()==keys.keys() and (len(rows),len(paths))==((1000,125) if diverse else (216,11)),"packet sizes")
    records = []
    idx = {k:i for i,k in enumerate(rows)}
    for k,x in rows.items():
        q = x["question"]
        first = "first marked" in q or "першому" in q
        second = "second marked" in q or "другому" in q
        check(first!=second,"order")
        p,rgb,ref = frames[x["frames"][-1]]
        c = controls[k]
        def select(seq):
            check(len(seq)==3 and seq[-1]==x["frames"][-1],"suffix")
            return torch.stack([frames[key][2] for key in seq[:2]])[int(second)]
        mark = select(x["frames"])
        check(torch.equal(mark,select(c["sham_frames"])),"unrequested mark")
        check(torch.equal(ref,select(c["withheld_frames"])),"withheld mark")
        y = keys[k]
        check(p==y["world"] and c["donor_id"]!=k and controls[c["donor_id"]]["donor_id"]==k,"pair")
        gold = torch.tensor([i%2 for i,n in enumerate(y["answer"].get("runs",[2304])) for _ in range(n)]).view(1,48,48).bool()
        records.append((p,rgb,ref,mark,gold,idx[c["donor_id"]]))
    p,rgb,ref,mark,gold,swap = zip(*records)
    return paths,images,packet,p,torch.stack(rgb),torch.stack(ref),torch.stack(mark),torch.stack(gold),torch.tensor(swap)


def main(folder,encoder,diverse=False):
    check(not diverse or encoder.endswith("-grid"),"diverse requires grid")
    check(encoder in ("qwen","dino","qwen-grid","dino-grid"),"invalid encoder")
    rgb,ref,mem,order,y,names,_,donor,fit,dev = probe.prepare(folder)
    srgb,sref,smark,sgold,snames = probe.small_panel()
    paths,images,packet,pn,prgb,pref,mark,pgold,pswap = transfer_panel(diverse)
    cache = encode(names,snames,paths,images,packet,encoder)
    grids = cache if encoder.endswith("-grid") else {"original":cache}
    for layout,bank in grids.items():
        evaluate(layout,bank,(rgb,ref,mem,order,y,names,donor,fit,dev),
                 (srgb,sref,smark,sgold,snames),(pn,prgb,pref,mark,pgold,pswap))


def evaluate(layout,cache,ordered_data,static_data,transfer_data):
    rgb,ref,mem,order,y,names,donor,fit,dev = ordered_data
    srgb,sref,smark,sgold,snames = static_data
    pn,prgb,pref,mark,pgold,pswap = transfer_data
    px = features(prgb,pref,mark,pn,cache)
    pempty = features(prgb,pref,torch.zeros_like(mark),pn,cache)
    pwrong = features(prgb,pref,mark,pn,cache,True)
    check(torch.equal(px[:,:3],px[pswap,:3]) and not torch.equal(px[:,3],px[pswap,3]),"transfer swap")
    check((px[:,3].flatten(1)!=px[pswap,3].flatten(1)).any(1).all(),"cue collision")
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
        settings = itertools.product((False,True),repeat=3) if layout=="original" else [(True,True,False)]
        for colour,vit,area in settings:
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
                ptest = {k:decode(v) for k,v in dict(own=px,absent=pempty,swap=px[pswap],wrong=pwrong).items()}
                for i in (0,1):
                    summary = {key:ordered(arms[key][i],gold,swap,tn)
                               for key in ("own","absent","swap","wrong")}
                    for key in ("static","static_wrong"):
                        score = probe.static_metrics(arms[key][i],sgold,snames)
                        score.pop("rows")
                        summary[key] = score
                    if not vit:
                        check(summary["own"]==summary["wrong"] and summary["static"]==summary["static_wrong"],"negative control")
                    summary["transfer"] = {k:ordered(v[i],pgold,pswap,pn) for k,v in ptest.items()}
                    report(layout=layout,seed=seed, colour=colour,vit=vit,area=area,gate=bool(i),seconds=seconds,**summary)


if __name__ == "__main__":
    check(sys.argv[3:] in ([],["--diverse"]),"optional --diverse")
    main(Path(sys.argv[1]),sys.argv[2],bool(sys.argv[3:]))
