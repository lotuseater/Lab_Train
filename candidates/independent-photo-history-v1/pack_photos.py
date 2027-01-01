"""Materialize the selected source-disjoint photos and letterboxed masks."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack
import csv
from pathlib import Path
import json
import io
from zipfile import ZipFile

import numpy as np
from PIL import Image

from assets import HOME, SIZE, author, digest, estimate_hash, historical, lines, prepare, write_image, write_jsonl


def materialize(repo, zips, cache, out, *, selection=HOME/"selection.jsonl",
                source_history=historical, asset_id="independent-photo-history-v1-assets"):
    pins, prior, hashes = source_history(repo)
    source_ids = {r["photo_id"] for r in prior}
    photo_ids = {r["source_rights"]["flickr_photo_id"] for r in prior}
    photos_sha = {r["archive_jpeg_sha256"] for r in prior}
    authors = {author(r["source_rights"]["creator_profile"]) for r in prior}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    selected = lines(selection)
    selected_ids = {r["id"] for r in selected}
    annotation = zips.parent/"seg.csv"
    masks_by_source = defaultdict(list)
    with annotation.open() as stream:
        for row in csv.DictReader(stream):
            if row["ImageID"] in selected_ids:
                masks_by_source[row["ImageID"]].append(row)
    photos, masks = [], []
    with ExitStack() as stack:
        archives = {}
        for entry in selected:
            i, split, proof = entry["id"], entry["split"], entry["proof"]
            if i[0] not in archives:
                archives[i[0]] = stack.enter_context(ZipFile(zips/f"{i[0]}.zip"))
            archive = archives[i[0]]
            result = prepare(entry,cache,archive)
            if result is None:
                raise ValueError(f"reviewed source changed: {i}")
            crop, square, targets, offset, (source_sha, flickr_sha, distance) = result
            image_hash = estimate_hash(crop)
            creator, credit = author(proof["creator_profile"]), proof["credit_in_open_images"].casefold()
            origin = proof["flickr_photo_id"]
            if (i in source_ids or origin in photo_ids or creator in authors or credit in credits
                or source_sha in photos_sha or min((image_hash ^ old).bit_count() for old in hashes) < 10):
                raise ValueError(f"overlapping photo or creator: {i}")
            source_ids.add(i)
            photo_ids.add(origin)
            authors.add(creator)
            credits.add(credit)
            photos_sha.add(source_sha)
            hashes.add(image_hash)
            relative = f"{split}/photos/{i}.png"
            source = dict(photo_id=i, split=split, family=entry["family"], image=relative,
                          image_sha256=write_image(square,out/relative), source_rights=proof,
                          archive_jpeg_sha256=source_sha, flickr_jpeg_sha256=flickr_sha,
                          flickr_mirror_dhash_distance=distance, image_dhash64=f"{image_hash:016x}",
                          crop_size=crop.size, offset=offset)
            for j,t in enumerate(targets):
                mask_path = f"{split}/masks/{i}-{j}.png"
                masks.append(dict(photo_id=i,target_id=f"{i}-{j}", mask=mask_path,
                                  mask_sha256=write_image(t["mask"],out/mask_path),
                                  source_mask_sha256=digest(t["raw"]), source_annotation=t["upstream"],
                                  anchor=t["anchor"], codec_iou=t["codec_iou"],
                                  answer={"status":"outlined","runs":t["runs"]}))
            if background := entry.get("background"):
                x,y = background["anchor"]
                if any(np.asarray(t[field])[y-7:y+8, x-7:x+8].any()
                       for t in targets for field in ("mask","restored")):
                    raise ValueError(f"reviewed point in mask neighborhood: {i}")
                clear = True
                for meta in masks_by_source[i]:
                    im = Image.open(io.BytesIO(archive.read(meta["MaskPath"]))).convert("L")
                    if abs(im.width/im.height - crop.width/crop.height) > .028:
                        clear = False
                        break
                    a,b = offset
                    aligned = np.asarray(im.resize(crop.size,Image.Resampling.NEAREST))
                    if aligned[y-b-6:y-b+7,x-a-6:x-a+7].any():
                        clear = False
                        break
                if clear and len(masks_by_source[i]) >= len(targets):
                    source["background"] = {**background,"checked_masks":len(masks_by_source[i])}
                else:
                    source["background_rejected"] = "annotated object or unverified mask alignment at point"
            if len(targets) == 1 and "background" not in source:
                raise ValueError(f"single-instance source needs a verified background: {i}")
            photos.append(source)
    write_jsonl(out/"sources.jsonl",photos)
    write_jsonl(out/"masks.jsonl",masks)
    files = {f.relative_to(out).as_posix():digest(f.read_bytes())
             for f in sorted(out.rglob("*")) if f.is_file() and f.name != "MANIFEST.json"}
    spec = dict(id=asset_id,size=SIZE,grid=48,
                selection_sha256=digest(selection.read_bytes()),
                segmentation_index_sha256=digest(annotation.read_bytes()),previous_pins=pins,files=files)
    (out/"MANIFEST.json").write_text(json.dumps(spec,sort_keys=True,indent=2)+"\n")
    print(json.dumps(dict(photos=len(photos),masks=len(masks),
                          backgrounds=sum("background" in x for x in photos),
                          rejected=[x["photo_id"] for x in photos if "background_rejected" in x])))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("repo","zips","cache","out"):
        cli.add_argument(f"--{name}",type=Path,required=True)
    args = cli.parse_args()
    materialize(args.repo,args.zips,args.cache,args.out)
