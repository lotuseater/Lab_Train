"""Check the held split, actual marker pixels, source gold and factorial balance."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from source import annotations, author, digest, estimate_hash, history, lines


def table(path):
    return [json.loads(s) for s in gzip.decompress(path.read_bytes()).splitlines()]


def inverse_columns(geometry, side):
    center = np.arange(448) - geometry["paired_offset_x"]
    if side:
        center = 447 - center
    origin = center - geometry["centered_dx"]
    valid = (center >= 0) & (center < 448) & (origin >= 0) & (origin < 448)
    return origin[valid], valid


def transformed(array, geometry, side, filler):
    origin, valid = inverse_columns(geometry,side)
    result = np.full_like(array, filler)
    result[:,valid] = array[:,origin]
    return result


def mask_codec(runs):
    assert sum(runs)==48*48 and all(r>0 for r in runs[1:])
    flat = np.repeat(np.arange(len(runs))%2,runs).astype(np.uint8).reshape((48,48))
    return np.asarray(Image.fromarray(flat).resize((448,448),Image.Resampling.NEAREST),dtype=bool)


def verify(args, *, previous_sources=history, split="held"):
    raw = (args.assets/"MANIFEST.json").read_bytes()
    assets = json.loads(raw)
    data = json.loads((args.data/"MANIFEST.json").read_bytes())
    assert assets["split"] == data["split"] == split
    assert set(data["files"])=={f"{split}/inputs.jsonl.gz",f"{split}/key.jsonl.gz",f"{split}/controls.jsonl.gz","frames.jsonl.gz"}
    assert {p.relative_to(args.data).as_posix() for p in args.data.rglob("*") if p.is_file()}=={
        "MANIFEST.json",*data["files"]
    }
    assert data["asset_manifest_sha256"] == digest(raw)
    assert assets["segmentation_sha256"] == digest((args.zips.parent/"seg.csv").read_bytes())
    for path,check in assets["files"].items():
        assert digest((args.assets/path).read_bytes())==check
    for path,check in data["files"].items():
        assert digest((args.data/path).read_bytes())==check["sha256"] and len(table(args.data/path))==check["rows"]
    sources={r["photo_id"]:r for r in lines(args.assets/"sources.jsonl")}
    pins, earlier, signatures=previous_sources(args.repo)
    assert pins==assets["prior"]
    min_old=64
    for field in (lambda r:r["photo_id"],lambda r:author(r["source_rights"]["creator_profile"]),
                  lambda r:r["source_rights"]["credit_in_open_images"].casefold(),
                  lambda r:r["source_rights"]["flickr_photo_id"],lambda r:r["archive_jpeg_sha256"],
                  lambda r:r["image_sha256"]):
        now={field(r) for r in sources.values()}
        assert len(now)==len(sources) and not now.intersection(field(r) for r in earlier)
    before=set(signatures)
    by_world, labels, bounds = {}, {}, []
    upstream=annotations(args.zips.parent/"seg.csv",sources)
    for p,row in sources.items():
        assert row["split"]==split and row["duplicate_family"]==p
        assert row["source_rights"]["license"] == "https://creativecommons.org/licenses/by/2.0/"
        image=Image.open(args.assets/row["image"]).convert("RGB")
        x,y=row["offset"]
        w,h=row["crop_size"]
        crop=image.crop((x,y,x+w,y+h))
        original=estimate_hash(crop)
        reflection=estimate_hash(crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
        assert original==int(row["image_dhash64"],16)
        assert min((u^v).bit_count() for u in (original,reflection) for v in signatures)>=10
        min_old=min(min_old,min((u^v).bit_count() for u in (original,reflection) for v in before))
        signatures.update((original,reflection))
        with ZipFile(args.zips/f"{p[0]}.zip") as archive:
            gold_bytes=archive.read(row["annotation"]["MaskPath"])
            assert digest(gold_bytes)==row["original_mask_sha256"]
            source_gold=Image.open(io.BytesIO(gold_bytes)).convert("L").point(lambda v:255 if v else 0)
            source_gold=source_gold.resize((w,h),Image.Resampling.NEAREST)
            padded=Image.new("L",(448,448))
            padded.paste(source_gold,(x,y))
            mask=np.asarray(padded)>0
            assert np.array_equal(mask,np.asarray(Image.open(args.assets/row["mask"]))>0)
            geometry=row["geometry"]
            u,v=geometry["background"]
            assert row["checked_masks"]==len(upstream[p])>0
            for meta in upstream[p]:
                with Image.open(io.BytesIO(archive.read(meta["MaskPath"]))) as m:
                    assert abs(m.width/m.height-w/h)<=.028
                    aligned=m.convert("L").resize((w,h),Image.Resampling.NEAREST)
                    assert aligned.crop((u-x-7,v-y-7,u-x+8,v-y+8)).getbbox() is None
        for side in (0,1):
            by_world[p,side]=transformed(np.asarray(image),geometry,side,127)
            labels[p,side]=transformed(mask,geometry,side,False)

    frames={r["id"]:r for r in table(args.data/"frames.jsonl.gz")}
    pixels, marker_centers={},{}
    for f,r in frames.items():
        im=Image.open(args.frames/(f+".png")).convert("RGB")
        assert digest(im.tobytes())==f
        pixels[f]=np.asarray(im)
        clean=by_world[r["world"],r["side"]]
        if r["role"]=="clean":
            assert np.array_equal(pixels[f],clean)
            continue
        changed=(pixels[f]!=clean).any(axis=2)
        y,x=np.where(changed)
        mx,my=(int(x.min()+x.max())//2,int(y.min()+y.max())//2)
        assert (int(x.min()),int(y.min()),int(x.max()),int(y.max()))==(mx-8,my-8,mx+8,my+8)
        assert not changed[my,mx]
        marker_centers[f]=(mx,my)
    inputs,keys,controls=({r["id"]:r for r in table(args.data/split/f"{kind}.jsonl.gz")}
                          for kind in ("inputs","key","controls"))
    assert inputs.keys()==keys.keys()==controls.keys() and len(inputs)==data["rows"]
    per_group=Counter()
    ious=[]
    for ident,x in inputs.items():
        assert set(x)=={"id","question","frames"}
        k,c=keys[ident],controls[ident]
        assert len(x["frames"])==3
        world,side=k["world"],k["side"]
        assert all((frames[f]["world"],frames[f]["side"])==(world,side) for f in x["frames"])
        assert [frames[f]["role"] for f in x["frames"]]==["marker","marker","clean"]
        slot=0 if ("first marked" in x["question"] or "першому" in x["question"]) else 1
        assert slot+1==k["ordinal"]
        chosen=x["frames"][slot]
        mx,my=marker_centers[chosen]
        assert [mx,my]==k["anchor"]
        mask=labels[world,side]
        present=bool(mask[my,mx])
        if present:
            assert k["answer"]["status"]=="outlined"
            recovered=mask_codec(k["answer"]["runs"])
            assert recovered[my,mx]
            iou=np.logical_and(mask,recovered).sum()/np.logical_or(mask,recovered).sum()
            assert abs(iou-k["codec_iou"])<1e-12
            assert iou>=.72
            ious.append(iou)
        else:
            assert k["answer"]=={"status":"target_absent"}
            d=distance_transform_edt(~mask)[my,mx]
            assert 11<=d<=25
            bounds.append(d)
        donor=inputs[c["donor_id"]]
        assert donor["question"]==x["question"] and donor["frames"]==x["frames"][1::-1]+x["frames"][2:]
        assert controls[donor["id"]]["donor_id"]==ident and keys[donor["id"]]["pair"]==k["pair"]
        assert keys[donor["id"]]["answer"]["status"]!=k["answer"]["status"]
        clean=x["frames"][-1]
        sham=c["sham_frames"]
        assert c["withheld_frames"]==[clean]*3 and sham[-1]==clean and sham[slot]==chosen
        assert frames[sham[1-slot]]["role"]=="sham"
        assert marker_centers[sham[1-slot]]==marker_centers[x["frames"][1-slot]]
        assert np.array_equal((pixels[sham[1-slot]]!=pixels[clean]).any(axis=2),
                              (pixels[x["frames"][1-slot]]!=pixels[clean]).any(axis=2))
        assert sources[world]["fold"]==k["fold"]==keys[donor["id"]]["fold"]
        per_group[world,k["language"],slot,mx,my,present]+=1
    for world,lang,slot,mx,my,status in per_group:
        assert per_group[world,lang,slot,mx,my,status]==per_group[world,lang,slot,mx,my,not status]==1
    return dict(worlds=len(sources),folded_worlds=dict(Counter(r["fold"] for r in sources.values())),
                families=Counter(r["family"] for r in sources.values()),rows=len(inputs),
                exact_coordinate_match_by_world_language_ordinal=True,
                independent_prior_worlds=len(earlier),min_prior_dhash=min_old,
                mask_iou_mean=float(np.mean(ious)), mask_iou_min=min(ious),
                boundary_distance_pixels=[min(bounds),float(np.median(bounds)),max(bounds)])


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("repo","assets","data","frames","zips"):
        cli.add_argument(f"--{name}",type=Path,required=True)
    print(json.dumps(verify(cli.parse_args()),indent=2,sort_keys=True))
