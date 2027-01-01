"""Build mirrored edge negatives with independently matched foreground clearance."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
import io
import json
import runpy
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, maximum_filter

from acquire_edge import history, stable
from assemble import build, pack, render_views
from assets import author, estimate_hash, lines, prepare, write_image, write_jsonl
from source import annotations, union_masks

HERE = Path(__file__).resolve().parent
VERIFY = HERE.parent / "photo-coordinate-control-v1" / "verify.py"
RELEASE = "photo-hard-edge-train-v1"
AREA_SMALL = .08
NEAR_OTHER = 36


def outline_options(target, union, offset, size, photo_id):
    gold = np.asarray(target["mask"]) > 0
    coarse = np.asarray(target["restored"]) > 0
    inside = distance_transform_edt(gold)
    outside = distance_transform_edt(~gold)
    allowed = (~maximum_filter(union | coarse, size=15)) & (outside >= 11) & (outside <= 21)
    other = union & ~gold
    near_other = distance_transform_edt(~other) if other.any() else None
    area = float(gold.mean())
    x0,y0 = offset
    w,h = size
    safe = np.zeros_like(gold)
    safe[y0+12:y0+h-12,x0+12:x0+w-12] = True
    foreground = (inside >= 11) & (inside <= 22) & coarse & safe
    allowed &= safe
    preferred = 36 if int(stable(photo_id)[-1],16)%2 else -36
    candidates = []
    for y in range(36,412,3):
        inside_x = np.flatnonzero(foreground[y])
        for q in np.flatnonzero(allowed[y])[::3]:
            bg_distance = outside[y,q]
            p_options = inside_x[((inside_x+q)%2==1) & (abs(inside_x-q)>=32) &
                                 (abs(inside_x-q)<=144) & (abs(inside[y,inside_x]-bg_distance)<=2)]
            for p in p_options[::2]:
                fg_distance = inside[y,p]
                center = (447-int(p)-int(q))//2
                displacement = next((dx for dx in (preferred,-preferred,0) if abs(dx)+abs(center)<=92),None)
                if displacement is None:
                    continue
                other_distance = float(near_other[y,q]) if near_other is not None else None
                score = (abs(fg_distance-bg_distance)*2.3 + abs(bg_distance-13)*.45
                         + abs(abs(p-q)-65)*.045 + abs(center)*.035 - abs(y-223.5)*.02
                         - (3.8 if other_distance is not None and other_distance<=NEAR_OTHER else 0))
                candidates.append((score,int(p),int(q),y,center,displacement,
                                   float(fg_distance),float(bg_distance),other_distance))
    choices = []
    for _,p,q,y,center,displacement,near,far,other_distance in sorted(candidates,key=lambda x:x[:4]):
        if any((q-opt["background"][0])**2+(y-opt["background"][1])**2<23**2 for opt in choices):
            continue
        choices.append(dict(foreground=[p,y],background=[q,y],centered_dx=center,paired_offset_x=displacement,
                            boundary_distance=far,foreground_distance=near,other_annotation_distance=other_distance,
                            original_mask_canvas_fraction=area))
        if len(choices)==5:
            break
    return choices


def scout(args):
    _, older, hashes = history(args.repo)
    ids = {r["photo_id"] for r in older}
    authors = {author(r["source_rights"]["creator_profile"]) for r in older}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in older}
    original = {r["source_rights"]["flickr_photo_id"] for r in older}
    verified = [r for r in lines(args.receipt) if r["status"]=="rights_verified" and r["id"] not in ids]
    upstream = annotations(args.zips.parent/"seg.csv",{r["id"] for r in verified})
    args.out.mkdir(parents=True,exist_ok=True)
    found,counts = [],Counter()
    with ExitStack() as stack:
        archives = {}
        for entry in sorted(verified,key=lambda r:(r["family"]!="buildings",stable("edge-option/"+r["id"]))):
            p,proof = entry["id"],entry["proof"]
            creator,credit = author(proof["creator_profile"]),proof["credit_in_open_images"].casefold()
            cap = {"buildings":34,"made objects":4,"animals":2}[entry["family"]]
            if (creator in authors or credit in credits or proof["flickr_photo_id"] in original
                    or counts[entry["visual_class"]]>=cap):
                continue
            if p[0] not in archives:
                archives[p[0]]=stack.enter_context(ZipFile(args.zips/f"{p[0]}.zip"))
            archive=archives[p[0]]
            candidate=prepare(entry,args.cache,archive)
            if candidate is None:
                continue
            photo,tile,targets,offset,_=candidate
            normal=estimate_hash(photo)
            mirror=estimate_hash(photo.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
            if min((u^v).bit_count() for u in (normal,mirror) for v in hashes)<10:
                continue
            target,=targets
            try:
                union=union_masks(p,photo,offset,upstream,archive)
            except ValueError:
                continue
            options=[]
            for geometry in outline_options(target,union,offset,photo.size,p):
                try:
                    render_views(tile,target["mask"],geometry)
                except ValueError:
                    continue
                options.append(geometry)
            if not options:
                continue
            hashes.update((normal,mirror))
            authors.add(creator)
            credits.add(credit)
            original.add(proof["flickr_photo_id"])
            counts[entry["visual_class"]]+=1
            write_image(tile,args.out/f"{p}.png")
            write_image(target["mask"],args.out/f"{p}-mask.png")
            write_image(Image.fromarray(union.astype(np.uint8)*255),args.out/f"{p}-all.png")
            found.append(dict(entry=entry,options=options))
    result=sorted(found,key=lambda r:(r["entry"]["family"],r["entry"]["visual_class"],r["entry"]["id"]))
    write_jsonl(args.out/"options.jsonl",result)
    print(json.dumps(dict(options=len(result),families=Counter(r["entry"]["family"] for r in result))))


def qualify(args):
    checks = runpy.run_path(str(VERIFY))
    report=checks["verify"](args,previous_sources=history,split="train")
    source=lines(args.assets/"sources.jsonl")
    originals=annotations(args.zips.parent/"seg.csv",{r["photo_id"] for r in source})
    matched, small, adjacent, categories, offcenter=[],Counter(),Counter(),Counter(),Counter()
    rendered_deltas = []
    row_counts = Counter((r["language"],r["answer"]["status"])
                         for r in checks["table"](args.data/"train/key.jsonl.gz"))
    assert set(row_counts)=={(lang,status) for lang in ("en","uk")
                             for status in ("outlined","target_absent")}
    assert set(row_counts.values())=={4*len(source)}
    for row in source:
        g=row["geometry"]
        p=row["photo_id"]
        category=row["family"]
        x,y=g["foreground"]
        bx,by=g["background"]
        mask=np.asarray(Image.open(args.assets/row["mask"]))>0
        inside=float(distance_transform_edt(mask)[y,x])
        outside=float(distance_transform_edt(~mask)[by,bx])
        assert y==by and 11<=inside<=22 and 11<=outside<=21
        assert inside==g["foreground_distance"] and outside==g["boundary_distance"]
        assert abs(inside-outside)<=2
        matched.append(abs(inside-outside))
        x0,y0=row["offset"]
        width,height=row["crop_size"]
        with ZipFile(args.zips/f"{p[0]}.zip") as archive:
            annotated=np.zeros((448,448),dtype=bool)
            for annotation in originals[p]:
                with Image.open(io.BytesIO(archive.read(annotation["MaskPath"]))) as im:
                    annotated[y0:y0+height,x0:x0+width] |= np.asarray(im.convert("L").resize(
                        (width,height),Image.Resampling.NEAREST))>0
        other=annotated & ~mask
        if other.any():
            distance=float(distance_transform_edt(~other)[by,bx])
            assert g["other_annotation_distance"]==distance
            if distance<=NEAR_OTHER:
                adjacent[category]+=1
        else:
            assert g["other_annotation_distance"] is None
        if mask.mean()<=AREA_SMALL:
            small[category]+=1
        offset=g["paired_offset_x"]
        center_x=x+g["centered_dx"]
        center_bx=bx+g["centered_dx"]
        viewpoints=(center_x+offset,447-center_x+offset)
        backpoints=(center_bx+offset,447-center_bx+offset)
        for side,(view_x,view_bx) in enumerate(zip(viewpoints,backpoints)):
            view_mask=checks["transformed"](mask,g,side,False)
            view_inside=float(distance_transform_edt(view_mask)[y,view_x])
            view_outside=float(distance_transform_edt(~view_mask)[by,view_bx])
            assert abs(view_inside-view_outside)<=2
            assert 11<=view_inside<=22 and 11<=view_outside<=21
            rendered_deltas.append(abs(view_inside-view_outside))
        if any(abs(v-223.5)>=56 for v in viewpoints):
            offcenter[category]+=1
        assert abs(float(mask.mean())-g["original_mask_canvas_fraction"])<1e-12
        categories[category]+=1
    report.update(geometry="coordinate and absolute target-edge clearance match",
                  clearance_abs_delta_median=float(np.median(matched)),clearance_abs_delta_max=max(matched),
                  rendered_clearance_abs_delta_max=max(rendered_deltas),
                  rows_by_language_status={f"{lang}/{status}": n for (lang,status),n in row_counts.items()},
                  small_worlds_area_at_most_008=dict(small),near_other_mask_within_36_worlds=dict(adjacent),
                  offcenter_worlds=dict(offcenter),sources_by_family=dict(categories),
                  upstream_split="Open Images test; Lab_Train train only")
    return report


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    modes=cli.add_subparsers(dest="mode",required=True)
    for mode,paths in (("scout",("repo","zips","cache","receipt","out")),
                       ("pack",("repo","zips","cache","assets")),
                       ("sequence",("assets","out","frames")),
                       ("verify",("repo","zips","assets","data","frames"))):
        parser=modes.add_parser(mode)
        for name in paths:
            parser.add_argument(f"--{name}",type=Path,required=True)
    args=cli.parse_args()
    if args.mode=="scout":
        scout(args)
    elif args.mode=="pack":
        selection=HERE/"selection.jsonl"
        assert all(r["split"]=="train" and r["upstream_split"]==r["source"]["Subset"]=="test"
                   for r in lines(selection))
        pack(args,selection=selection,previous_sources=history,release=RELEASE,split="train")
    elif args.mode=="sequence":
        build(args.assets,args.out,args.frames,release=RELEASE,split="train")
    else:
        print(json.dumps(qualify(args),sort_keys=True,indent=2))
