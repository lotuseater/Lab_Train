"""Emit paired, history-required sequences and separately pinned scoring keys."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
import gzip
import json
from pathlib import Path

from PIL import Image, ImageDraw

HOME = Path(__file__).resolve().parent
GAPS = (0, 8, 64)
PROMPTS = {
    "en": "Outline on the final photo the object indicated by the ring in the {ordinal} marked photo. Return 48×48 row-major runs alternating background and object, beginning with background, as JSON with status outlined and runs. If that ring points to background, return status target_absent.",
    "uk": "На фінальному фото обведіть об’єкт, на який вказує кільце на {ordinal} позначеному фото. Поверніть JSON зі статусом outlined і runs для маски 48×48 по рядках. Чергуйте тло й об’єкт, починаючи з тла. Якщо кільце вказує на тло, поверніть статус target_absent.",
}
ORDINALS = {"en": ("first", "second"), "uk": ("першому", "другому")}


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def save_rows(path, rows):
    raw = "".join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
                  for x in rows).encode()
    blob = gzip.compress(raw,mtime=0)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(blob)
    return dict(rows=len(rows),sha256=digest(blob))


def marker(image, point, alternate):
    view = image.copy()
    draw = ImageDraw.Draw(view)
    x,y = point
    draw.rectangle((x-8,y-8,x+8,y+8),outline="black",width=2)
    draw.rectangle((x-6,y-6,x+6,y+6),outline="white",width=2)
    draw.rectangle((x-4,y-4,x+4,y+4),outline="#00d7ff" if alternate else "#ff00ce",width=2)
    return view


def build(assets,out,frame_dir, *, panel_id="independent-photo-history-v1", splits=("train","held")):
    raw = (assets/"MANIFEST.json").read_bytes()
    frozen = json.loads(raw)
    for name,expected in frozen["files"].items():
        if digest((assets/name).read_bytes()) != expected:
            raise ValueError(f"asset drift: {name}")
    sources = read(assets/"sources.jsonl")
    by_source = defaultdict(list)
    for target in read(assets/"masks.jsonl"):
        by_source[target["photo_id"]].append(target)
    frames, options, clean = {}, {}, {}
    if frame_dir is not None:
        frame_dir.mkdir(parents=True,exist_ok=True)

    def register(image,photo,role,index=None):
        h = digest(image.tobytes())
        metadata = dict(photo_id=photo, role=role, option=index)
        if frames.setdefault(h,metadata) != metadata:
            raise ValueError("identical bytes used by incompatible frames")
        if frame_dir is not None:
            image.save(frame_dir/(h+".png"))
        return h

    for source in sources:
        p = source["photo_id"]
        im = Image.open(assets/source["image"]).convert("RGB")
        clean[p] = register(im,p,"clean")
        opt = list(by_source[p])
        if background := source.get("background"):
            opt.append(dict(target_id=None,anchor=background["anchor"], answer={"status":"target_absent"}))
        options[p] = []
        for i,t in enumerate(opt):
            own = register(marker(im,t["anchor"],False),p,"marker",i)
            sham = register(marker(im,t["anchor"],True),p,"sham",i)
            options[p].append((own,sham,t["target_id"],t["answer"]))

    out.mkdir(parents=True,exist_ok=True)
    names, summary = {}, {}
    for split,gap in product(splits,GAPS):
        photos = sorted(r["photo_id"] for r in sources if r["split"] == split)
        if len(photos) < 2:
            raise ValueError(f"each split needs a distinct distractor source: {split}")
        prompts, keys, controls = [], [], []
        for pos,p in enumerate(photos):
            distractors = [clean[photos[(pos+1+j%(len(photos)-1))%len(photos)]] for j in range(gap)]
            suffix = [*distractors,clean[p]]
            for (a,b), lang, ordinal in product(combinations(range(len(options[p])),2),PROMPTS,range(2)):
                question = PROMPTS[lang].format(ordinal=ORDINALS[lang][ordinal])
                group = f"{p}/{gap}/{lang}/{ordinal}/{a}/{b}"
                ids = ["ph-"+digest(f"13748/{group}/{order}".encode())[:24] for order in (0,1)]
                for order, first_two in enumerate(((a,b),(b,a))):
                    ident = ids[order]
                    selected = first_two[ordinal]
                    own = [options[p][i][0] for i in first_two]
                    sham = [options[p][i][int(k != ordinal)] for k,i in enumerate(first_two)]
                    prompts.append(dict(id=ident,frames=own+suffix,question=question))
                    keys.append(dict(id=ident,world=p,pair=group,language=lang,requested_ordinal=ordinal+1,
                                     target_id=options[p][selected][2],answer=options[p][selected][3]))
                    controls.append(dict(id=ident,donor_id=ids[1-order],
                                         withheld_frames=[clean[p],clean[p],*suffix],sham_frames=sham+suffix))
        space = f"{split}/gap-{gap}"
        for name,entries in (("inputs",prompts),("key",keys),("controls",controls)):
            path = f"{space}/{name}.jsonl.gz"
            names[path] = save_rows(out/path,entries)
        summary[space] = dict(worlds=len(photos),rows=len(prompts),pairs=len(prompts)//2,
                              absent_rows=sum(k["target_id"] is None for k in keys))
    names["frames.jsonl.gz"] = save_rows(out/"frames.jsonl.gz",[
        dict(id=k,**v) for k,v in sorted(frames.items())])
    manifest = dict(id=panel_id,asset_manifest_sha256=digest(raw),
                    frame_identity="sha256 of decoded 448x448 RGB bytes",gap_unit="distractor frames",
                    cue_shapes="three nested square outlines, center at reviewed anchor",
                    files=names, views=summary)
    (out/"MANIFEST.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--assets",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--frames",type=Path)
    args = cli.parse_args()
    build(args.assets,args.out,args.frames)
