"""Make held-only mirrored cue controls from frozen, reviewed photographs."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack
from itertools import product
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image

from source import annotations, author, digest, estimate_hash, history, lines, prepare, stable, union_masks, write_image, write_jsonl
from build_sequences import ORDINALS, PROMPTS, marker, save_rows
from pack import encode

HERE = Path(__file__).resolve().parent
RELEASE = "photo-coordinate-control-v1"


def transform(image, spec, side):
    centered = Image.new(image.mode, image.size, (127,127,127) if image.mode == "RGB" else 0)
    centered.paste(image, (spec["centered_dx"], 0))
    if side:
        centered = centered.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    result = Image.new(image.mode, image.size, (127,127,127) if image.mode == "RGB" else 0)
    result.paste(centered, (spec["paired_offset_x"], 0))
    return result


def point(anchor, spec, side):
    x, y = anchor
    x += spec["centered_dx"]
    if side:
        x = 447 - x
    return [x + spec["paired_offset_x"], y]


def render_views(image, gold, spec):
    positive, background = spec["foreground"], spec["background"]
    views = []
    for side in (0, 1):
        tile = transform(image, spec, side)
        transformed = transform(gold, spec, side)
        a, b = (point(anchor, spec, side) for anchor in (positive, background))
        if any(not 9 <= v <= 438 for anchor in (a,b) for v in anchor):
            raise ValueError("cue marker outside canvas")
        if np.count_nonzero(transformed) < .95 * np.count_nonzero(gold):
            raise ValueError("crop removed more than 5% of selected mask")
        runs, iou, restore = encode(transformed, 48)
        if iou < .72 or not restore.getpixel(a) or not transformed.getpixel(a):
            raise ValueError("target failed transformed mask qualification")
        x,y = b
        if any(np.asarray(m)[y-7:y+8,x-7:x+8].any() for m in (transformed, restore)):
            raise ValueError("background lies in a target mask neighborhood")
        for anchor in (a,b):
            x,y = anchor
            for alt in (False, True):
                dy, dx = np.nonzero((np.asarray(tile) != np.asarray(marker(tile, anchor, alt))).any(axis=2))
                if (dx.min(), dy.min(), dx.max(), dy.max()) != (x-8,y-8,x+8,y+8):
                    raise ValueError("marker does not have full visible bounds")
        views.append((tile, transformed, [a,b], runs, iou))
    if views[0][2] != views[1][2][::-1]:
        raise ValueError("mirroring did not exchange cue coordinates")
    return views


def fold_map(entries):
    groups = defaultdict(list)
    for entry in entries:
        groups[entry["family"]].append(entry["id"])
    return {p: i % 5 for members in groups.values()
            for i,p in enumerate(sorted(members, key=lambda x: stable("coord-fold/"+x)))}


def pack(args, *, selection=HERE/"selection.jsonl", previous_sources=history, release=RELEASE, split="held"):
    entries = lines(selection)
    folds = fold_map(entries)
    pins, earlier, hashes = previous_sources(args.repo)
    known = [
        {r["photo_id"] for r in earlier},
        {author(r["source_rights"]["creator_profile"]) for r in earlier},
        {r["source_rights"]["credit_in_open_images"].casefold() for r in earlier},
        {r["source_rights"]["flickr_photo_id"] for r in earlier},
        {r["archive_jpeg_sha256"] for r in earlier},
    ]
    upstream = annotations(args.zips.parent/"seg.csv", folds)
    photos = []
    with ExitStack() as stack:
        zips = {}
        for entry in entries:
            p, proof, spec = (entry[k] for k in ("id","proof","geometry"))
            if p[0] not in zips:
                zips[p[0]] = stack.enter_context(ZipFile(args.zips/f"{p[0]}.zip"))
            archive = zips[p[0]]
            outcome = prepare(entry,args.cache,archive)
            if outcome is None:
                raise ValueError(f"reviewed original has drifted: {p}")
            photo, tile, targets, offset, (original, flickr, delta) = outcome
            target, = targets
            signature = estimate_hash(photo)
            reflected = estimate_hash(photo.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
            if min((x^old).bit_count() for x in (signature,reflected) for old in hashes) < 10:
                raise ValueError(f"photo or mirror overlaps prior source: {p}")
            hashes.add(signature)
            for value, seen in zip((p, author(proof["creator_profile"]), proof["credit_in_open_images"].casefold(),
                                    proof["flickr_photo_id"], original), known, strict=True):
                if value in seen:
                    raise ValueError(f"source or creator overlap: {p}")
                seen.add(value)
            union = union_masks(p,photo,offset,upstream,archive)
            x,y = spec["background"]
            if union[y-7:y+8,x-7:x+8].any() or not spec["surface"]:
                raise ValueError(f"background is not reviewed and clean: {p}")
            views = render_views(tile,target["mask"],spec)
            image_path = f"photos/{p}.png"
            mask_path = f"masks/{p}.png"
            photos.append(dict(photo_id=p,family=entry["family"],visual_class=entry["visual_class"],
                               duplicate_family=p,fold=folds[p], split=split, source_rights=proof,
                               archive_jpeg_sha256=original,flickr_jpeg_sha256=flickr,flickr_dhash=delta,
                               image_dhash64=f"{signature:016x}", original_mask_sha256=digest(target["raw"]),
                               annotation=target["upstream"], crop_size=photo.size, offset=offset,
                               image=image_path, image_sha256=write_image(tile,args.assets/image_path),
                               mask=mask_path, mask_sha256=write_image(target["mask"],args.assets/mask_path),
                               checked_masks=len(upstream[p]), geometry=spec,
                               mask_min_iou=min(v[-1] for v in views)))
    write_jsonl(args.assets/"sources.jsonl",photos)
    files = {p.relative_to(args.assets).as_posix():digest(p.read_bytes())
             for p in sorted(args.assets.rglob("*")) if p.is_file() and p.name != "MANIFEST.json"}
    spec = dict(id=release+"-assets", split=split, prior=pins,files=files,
                selection_sha256=digest(selection.read_bytes()),
                segmentation_sha256=digest((args.zips.parent/"seg.csv").read_bytes()))
    (args.assets/"MANIFEST.json").write_text(json.dumps(spec,indent=2,sort_keys=True)+"\n")


def build(assets, out, scratch, *, release=RELEASE, split="held"):
    raw = (assets/"MANIFEST.json").read_bytes()
    spec = json.loads(raw)
    for name, expected in spec["files"].items():
        if digest((assets/name).read_bytes()) != expected:
            raise ValueError(f"asset checksum failed: {name}")
    sources = lines(assets/"sources.jsonl")
    frames, inputs, controls, keys = {}, [], [], []
    if scratch:
        scratch.mkdir(parents=True,exist_ok=True)

    def register(image, world, side, role, option=None):
        ident = digest(image.tobytes())
        meta = dict(id=ident,world=world,side=side,role=role,option=option)
        if frames.setdefault(ident,meta) != meta:
            raise ValueError("duplicate incompatible frame")
        if scratch:
            image.save(scratch/(ident+".png"))
        return ident

    for row in sources:
        world = row["photo_id"]
        image = Image.open(assets/row["image"]).convert("RGB")
        mask = Image.open(assets/row["mask"]).convert("L")
        for side, (photo, _, anchors, runs, iou) in enumerate(render_views(image,mask,row["geometry"])):
            clean = register(photo,world,side,"clean")
            cue = [[register(marker(photo,xy,alt),world,side,role,index)
                    for alt,role in ((False,"marker"),(True,"sham"))]
                   for index,xy in enumerate(anchors)]
            for lang,ordinal in product(PROMPTS,range(2)):
                group = f"{world}/{side}/{lang}/{ordinal}"
                ids = ["pc-"+stable(f"{release}/{group}/{order}")[:22] for order in (0,1)]
                for order, arrangement in enumerate(((0,1),(1,0))):
                    selected = arrangement[ordinal]
                    ident = ids[order]
                    question = PROMPTS[lang].format(ordinal=ORDINALS[lang][ordinal])
                    inputs.append(dict(id=ident,question=question,frames=[cue[v][0] for v in arrangement]+[clean]))
                    keys.append(dict(id=ident,world=world,pair=group,language=lang,fold=row["fold"],side=side,
                                     ordinal=ordinal+1,anchor=anchors[selected],codec_iou=iou if selected==0 else None,
                                     answer=({"status":"outlined","runs":runs} if selected==0 else {"status":"target_absent"})))
                    controls.append(dict(id=ident,donor_id=ids[1-order],withheld_frames=[clean]*3,
                                         sham_frames=[cue[v][int(j!=ordinal)] for j,v in enumerate(arrangement)]+[clean]))
    tables = {f"{split}/inputs.jsonl.gz":inputs,f"{split}/key.jsonl.gz":keys,
              f"{split}/controls.jsonl.gz":controls,"frames.jsonl.gz":list(frames.values())}
    files = {name:save_rows(out/name,records) for name,records in tables.items()}
    spec = dict(id=release,split=split,asset_manifest_sha256=digest(raw),worlds=len(sources),
                rows=len(inputs),pairs=len(inputs)//2,files=files,
                folded_worlds=dict(Counter(r["fold"] for r in sources)))
    (out/"MANIFEST.json").write_text(json.dumps(spec,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode",required=True)
    p = modes.add_parser("pack")
    b = modes.add_parser("sequence")
    for name in ("repo","zips","cache","assets"):
        p.add_argument(f"--{name}",type=Path,required=True)
    for name in ("assets","out","frames"):
        b.add_argument(f"--{name}",type=Path,required=name!="frames")
    args = cli.parse_args()
    if args.mode=="pack":
        pack(args)
    else:
        build(args.assets,args.out,args.frames)
