"""Audit Qwen image spans and frozen patch evidence using #501 train only."""
import hashlib
import json
import time
from pathlib import Path

import torch
from PIL import Image
from torch.nn import functional as F
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL = "Qwen/Qwen3.5-2B"
REVISION = "15852e8c16360a2fea060d615a32b45270f8a8fc"


def require(value, why):
    if not value:
        raise ValueError(why)


def load():
    processor = AutoProcessor.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL, revision=REVISION, dtype=torch.bfloat16, attn_implementation="eager",
        use_safetensors=True).eval()
    return processor, model.model.visual.requires_grad_(False), model.config.image_token_id, model.config.text_config.max_position_embeddings


@torch.no_grad()
def patches(tower, batch, full):
    traces = []
    handles = []
    if full:
        for i in (7,15):
            handles.append(tower.blocks[i].register_forward_hook(
                lambda module,args,result: traces.append(result.float().reshape(196,4,1024).mean(1))))
    try:
        result = tower(batch["pixel_values"].to(torch.bfloat16),grid_thw=batch["image_grid_thw"])
    finally:
        for handle in handles:
            handle.remove()
    merged = result.pooler_output.float()
    require(merged.shape==(196,2048) and torch.isfinite(merged).all(),"merged rows")
    if not full:
        return merged
    require(len(traces)==2,"tower block taps")
    return F.normalize(torch.stack([F.pad(x,(0,1024)) for x in traces]+[merged]),dim=-1)


def audit(processor,tower,image_id,limit,frames,packet):
    # Hashes identify decoded pixels only. Do not pass them or the keys in the prompt.
    maps = {}
    raw = {}
    for key,image in frames.items():
        b = processor.image_processor(images=[image],return_tensors="pt")
        require(b["image_grid_thw"].tolist()==[[1,28,28]],"unexpected grid")
        raw[key] = hashlib.sha256(b["pixel_values"].numpy().tobytes()).hexdigest()
        maps[key] = patches(tower,b,False)
    require(len(set(raw.values()))==len(frames),"processed image collision")
    for gap in (0,8,64):
        questions = packet("inputs",gap)
        controls = packet("controls",gap)
        require(len(questions)==len(controls)==216,"row count")
        layouts = {}
        distances = []
        for key,x in questions.items():
            ids = x["frames"]
            c = controls[key]
            donor = questions[c["donor_id"]]
            require(ids[:2]==donor["frames"][:2][::-1] and ids[2:]==donor["frames"][2:]
                    and x["question"]==donor["question"] and len(ids)==gap+3,"pair")
            require(all(k in maps for k in ids+c["sham_frames"]+c["withheld_frames"]),"unknown frame")
            delta = (maps[ids[0]]-maps[ids[1]]).abs().amax(1)
            require(delta.max()>0,"merged token collision")
            distances.append(float(delta.max()))
            q = x["question"]
            if q in layouts:
                continue
            messages = [{"role":"user","content":[{"type":"image"} for _ in ids]+[{"type":"text","text":q}]}]
            text = processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False)
            batch = processor(text=[text],images=[frames[k] for k in ids],return_tensors="pt")
            tokens = batch["input_ids"][0]
            positions = (tokens==image_id).nonzero().flatten().view(len(ids),196)
            require((positions[:,1:]-positions[:,:-1]==1).all(),"noncontiguous image")
            require(batch["image_grid_thw"].tolist()==[[1,28,28]]*len(ids),"batch layout")
            # Match each processed frame to its single-image call, in order.
            for name,pixels in zip(ids,batch["pixel_values"].split(784),strict=True):
                require(hashlib.sha256(pixels.numpy().tobytes()).hexdigest()==raw[name],"frame order")
            n = len(tokens)
            layouts[q] = dict(tokens=n,under_configured_limit=n<=limit,
                              distances_from_end=[n-int(i[0]) for i in positions[:2]],
                              suffix_kept={w:[int((p>=n-w).sum()) for p in positions[:2]]
                                           for w in (2048,4096,8192,16384)})
            del batch
        require(len(layouts)==4,"question layouts")
        print(json.dumps(dict(kind="visibility",gap=gap,model=MODEL,revision=REVISION,limit=limit,
              rows=len(questions),frames=len(frames),tokens_per_image=196,min_pair_linf=min(distances),
              layouts=list(layouts.values())),sort_keys=True),flush=True)


def encode(paths,frames,packet):
    proc,tower,token,limit = load()
    audit(proc,tower,token,limit,frames,packet)
    cache = {}
    start = time.perf_counter()
    for name,path in paths.items():
        with Image.open(path) as im:
            image = im.convert("RGB").resize((448,448),Image.Resampling.BICUBIC)
        batch = proc.image_processor(images=[image],return_tensors="pt")
        cache[name] = patches(tower,batch,True)
    print(json.dumps(dict(kind="tower",photos=len(cache),seconds=time.perf_counter()-start,
                          bytes_per_photo=cache[name].numel()*4)),flush=True)
    return cache
