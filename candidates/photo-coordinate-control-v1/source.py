"""Find and freeze independent raw photographs for an exact coordinate control."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, maximum_filter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "photo-history-diverse-v1"))
from acquire_sources import history as earlier_history
from acquire_sources import author, digest, git_read, stable
from assets import estimate_hash, lines, prepare, write_image, write_jsonl

PIN513 = "5d5b2b9e75744ca80a109275f5f1f7d69d7007ca"
PATH513 = "candidates/photo-history-diverse-v1/assets/sources.jsonl"


def history(repo):
    pins, earlier, hashes = earlier_history(repo)
    blob = git_read(repo, PIN513, PATH513)
    extension = [json.loads(line) for line in blob.splitlines()]
    pins["513"] = dict(commit=PIN513, path=PATH513, sha256=digest(blob))
    return pins, earlier + extension, hashes | {int(s["image_dhash64"], 16) for s in extension}


def annotations(index, photos):
    by_photo = defaultdict(list)
    with index.open() as stream:
        for row in csv.DictReader(stream):
            if row["ImageID"] in photos:
                by_photo[row["ImageID"]].append(row)
    return by_photo


def union_masks(photo_id, photo, offset, index, archive):
    """Align the binary union of all upstream instance annotations."""
    masks = np.zeros((448, 448), dtype=bool)
    x, y = offset
    for meta in index[photo_id]:
        with Image.open(io.BytesIO(archive.read(meta["MaskPath"]))) as raw:
            if abs(raw.width / raw.height - photo.width / photo.height) > .028:
                raise ValueError("unaligned annotation")
            aligned = raw.convert("L").resize(photo.size, Image.Resampling.NEAREST)
        masks[y:y+photo.height, x:x+photo.width] |= np.asarray(aligned) > 0
    return masks


def options(target, annotated, offset, size, photo_id):
    gold = np.asarray(target["mask"]) > 0
    coarse = np.asarray(target["restored"]) > 0
    x0, y0 = offset
    width, height = size
    distance = distance_transform_edt(~gold)
    interior = (distance_transform_edt(gold) >= 9) & coarse
    outside = (~maximum_filter(annotated | coarse, size=15)) & (distance >= 11) & (distance <= 25)
    safe = np.zeros_like(gold)
    safe[y0+12:y0+height-12, x0+12:x0+width-12] = True
    direction = (-1, 1) if int(stable(photo_id)[-1], 16) % 2 else (1, -1)
    shifts = (direction[0] * 36, direction[1] * 36, 0)
    candidates = []
    for y in range(38, 410, 3):
        foreground = np.flatnonzero(interior[y] & safe[y])
        for q in np.flatnonzero(outside[y] & safe[y])[::3]:
            suitable = foreground[((foreground + q) % 2 == 1) & (abs(foreground-q) >= 36)
                                  & (abs(foreground-q) <= 144)]
            for p in suitable[::3]:
                shift = (447-int(p)-int(q)) // 2
                offset_x = next((v for v in shifts if abs(v) + abs(shift) <= 95), None)
                if offset_x is None:
                    continue
                rank = abs(distance[y, q] - 15) + abs(abs(p-q)-75)*.08 + abs(shift)*.07
                candidates.append((rank, int(p), int(q), y, shift, offset_x, float(distance[y, q])))
    picked = []
    for _, p, q, y, shift, offset_x, clearance in sorted(candidates):
        if any((q-r["background"][0])**2+(y-r["background"][1])**2 < 26**2 for r in picked):
            continue
        picked.append(dict(foreground=[p,y], background=[q,y], centered_dx=shift,
                           paired_offset_x=offset_x, boundary_distance=clearance))
        if len(picked) == 4:
            break
    return picked


def scout(args):
    _, prior, hashes = history(args.repo)
    ids = {row["photo_id"] for row in prior}
    creators = {author(r["source_rights"]["creator_profile"]) for r in prior}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    origins = {r["source_rights"]["flickr_photo_id"] for r in prior}
    acquired = [r for r in lines(args.receipt) if r["status"] == "rights_verified" and r["id"] not in ids]
    upstream = annotations(args.zips.parent/"seg.csv", {r["id"] for r in acquired})
    args.out.mkdir(parents=True, exist_ok=True)
    found, counts = [], Counter()
    with ExitStack() as stack:
        zips = {}
        for entry in sorted(acquired, key=lambda r: (r["family"] != "buildings", stable("coord/"+r["id"]))):
            p, proof = entry["id"], entry["proof"]
            creator, credit = author(proof["creator_profile"]), proof["credit_in_open_images"].casefold()
            if (creator in creators or credit in credits or proof["flickr_photo_id"] in origins
                    or counts[entry["visual_class"]] >= (10 if entry["family"] == "buildings" else 3)):
                continue
            if p[0] not in zips:
                zips[p[0]] = stack.enter_context(ZipFile(args.zips/f"{p[0]}.zip"))
            archive = zips[p[0]]
            result = prepare(entry, args.cache, archive)
            if result is None:
                continue
            photo, image, targets, offset, _ = result
            h = estimate_hash(photo)
            mirror = estimate_hash(photo.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
            if any(min((h^old).bit_count(), (mirror^old).bit_count()) < 10 for old in hashes):
                continue
            try:
                annotated = union_masks(p, photo, offset, upstream, archive)
            except ValueError:
                continue
            choices = options(targets[0], annotated, offset, photo.size, p)
            if choices:
                hashes.add(h)
                creators.add(creator)
                credits.add(credit)
                origins.add(proof["flickr_photo_id"])
                counts[entry["visual_class"]] += 1
                write_image(image, args.out/f"{p}.png")
                write_image(targets[0]["mask"], args.out/f"{p}-mask.png")
                found.append(dict(entry=entry, options=choices))
    found.sort(key=lambda row: (row["entry"]["family"], row["entry"]["visual_class"], row["entry"]["id"]))
    write_jsonl(args.out/"options.jsonl", found)
    print(json.dumps(dict(options=len(found), families=Counter(x["entry"]["family"] for x in found))))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("repo", "zips", "receipt", "cache", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    scout(parser.parse_args())
