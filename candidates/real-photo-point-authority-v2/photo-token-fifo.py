"""Qwen processor and explicit suffix-cache control for training episodes."""
import gzip
import hashlib
import importlib.util
import json
from collections import deque
from pathlib import Path

from PIL import Image
import torch
from transformers import AutoConfig, AutoProcessor
from qwen_photo_visibility import MODEL, REVISION, require

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = (2048,4096,8192,16384)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_panel(proc, token, version, expected, rows):
    home = ROOT / ("independent-photo-history-" + version)
    assets = home/"assets"
    data = home/"data"
    manifest = json.loads((data/"MANIFEST.json").read_bytes())
    raw = (assets/"MANIFEST.json").read_bytes()
    require(digest(raw)==manifest["asset_manifest_sha256"]==expected, "manifest")
    files = json.loads(raw)["files"]
    spec = importlib.util.spec_from_file_location("builder",ROOT/"independent-photo-history-v1/build_sequences.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)

    def asset(name):
        path = assets/name
        require(digest(path.read_bytes())==files[name],name)
        return path

    def packet(gap, kind):
        path = f"train/gap-{gap}/{kind}.jsonl.gz"
        content = (data/path).read_bytes()
        require(digest(content)==manifest["files"][path]["sha256"],path)
        result = {x["id"]:x for x in map(json.loads,gzip.decompress(content).splitlines())}
        require(len(result)==rows, "rows")
        return result

    images, processed = {}, {}
    def add(im):
        name = digest(im.tobytes())
        images[name] = im
        value = proc.image_processor(images=[im],return_tensors="pt")
        require(value.image_grid_thw.tolist()==[[1,28,28]],"grid")
        processed[name] = digest(value.pixel_values.numpy().tobytes())

    masks = builder.read(asset("masks.jsonl"))
    for item in builder.read(asset("sources.jsonl")):
        if item["split"]!="train":
            continue
        with Image.open(asset(item["image"])) as frame:
            im = frame.convert("RGB")
        add(im)
        points = [m["anchor"] for m in masks if m["photo_id"]==item["photo_id"]]
        if item.get("background"):
            points.append(item["background"]["anchor"])
        for point in points:
            for alternate in (True,False):
                add(builder.marker(im,point,alternate))
    require(len(set(processed.values()))==len(images),"processor collision")
    for gap in (0,8,64):
        xs,cs = packet(gap,"inputs"),packet(gap,"controls")
        layouts = {}
        groups = set()
        for k,x in xs.items():
            ids = x["frames"]
            q = x["question"]
            c = cs[k]
            d = c["donor_id"]
            groups.add(tuple(sorted([k,d])))
            require(d!=k and cs[d]["donor_id"]==k and xs[d]["question"]==q and
                    xs[d]["frames"]==ids[:2][::-1]+ids[2:] and len(ids)==3+gap,"donor")
            if version=="v2":
                require(len(set(ids[2:]))==gap+1,"repeated distractor")
            slot = int("second marked" in q or "другому" in q)
            require(c["sham_frames"][slot]==ids[slot] and c["sham_frames"][1-slot]!=ids[1-slot] and
                    c["sham_frames"][2:]==ids[2:] and c["withheld_frames"]==[ids[-1]]*2+ids[2:],"controls")
            require(all(f in processed for f in ids+c["sham_frames"]+c["withheld_frames"]) and
                    processed[ids[0]]!=processed[ids[1]],"mark")
            if q in layouts:
                continue
            msg = [{"role":"user","content":[{"type":"image"} for _ in ids]+[{"type":"text","text":q}]}]
            prompt = proc.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,enable_thinking=False)
            batch = proc(text=[prompt],images=[images[f] for f in ids],return_tensors="pt")
            for name,chunk in zip(ids,batch.pixel_values.split(784),strict=True):
                require(digest(chunk.numpy().tobytes())==processed[name],"preprocessor order")
            tokens = batch.input_ids[0]
            spans = (tokens==token).nonzero().flatten().view(len(ids),196)
            require((spans[:,1:]-spans[:,:-1]==1).all(),"image span")
            # Retain token ownership tags in a bounded FIFO, not full K/V.
            tags = torch.full_like(tokens,-1)
            for j,span in enumerate(spans):
                tags[span] = j
            stayed = {}
            for window in WINDOWS:
                fifo = deque(tags.tolist(),maxlen=window)
                stayed[window] = [fifo.count(j) for j in (0,1,len(ids)-1)]
            layouts[q] = dict(tokens=len(tokens),cue_and_final_tokens=stayed)
            del batch
        require(len(layouts)==4 and 2*len(groups)==rows,"layout count")
        print(json.dumps(dict(panel=version,revision=REVISION,processed=len(images),gap=gap,rows=rows,
                              pairs=len(groups),layouts=list(layouts.values())),sort_keys=True),flush=True)


if __name__ == "__main__":
    torch.set_num_threads(2)
    processor = AutoProcessor.from_pretrained(MODEL,revision=REVISION)
    image_token = AutoConfig.from_pretrained(MODEL,revision=REVISION).image_token_id
    check_panel(processor,image_token,"v1","7362b3735eb35fdb2505a6be0ce70661b6c8948df835c48bec8d5c51f1853228",216)
    check_panel(processor,image_token,"v2","edde0f8ff0b7596aff86b6ccd1786b5cafccbf4d1f6a5b5438576fc41d0584f0",1008)
