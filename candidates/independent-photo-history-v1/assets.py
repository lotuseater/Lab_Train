"""Screen new licensed photographs and transform image, anchor and gold together."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME.parent / "real-photo-small-adjacent-v1"))
from build_pack import author, digest, estimate_hash, git_read, lines, make_masks, pixel, plate, previous, rights, write_image, write_jsonl
from pack import encode

SIZE = 448
PIN493 = "46337e7a3af1697ce75ab450db521a8e36842c38"
PATH493 = "candidates/real-photo-small-adjacent-v1/data/sources.jsonl"


def historical(repo):
    pins, rows, hashes = previous(repo)
    raw = git_read(repo, PIN493, PATH493)
    last = [json.loads(line) for line in raw.splitlines()]
    pins["493"] = dict(commit=PIN493, path=PATH493, sha256=digest(raw))
    return pins, rows + last, hashes | {int(r["image_dhash64"], 16) for r in last}


def prepare(entry, cache, archive):
    i = entry["id"]
    raw = (cache / f"{i}.jpg").read_bytes()
    original = (cache / f"{i}.flickr.jpg").read_bytes()
    photo, mirror = plate(raw), plate(original)
    fingerprint = estimate_hash(photo)
    proof = rights(entry["source"], (cache / f"{i}.html").read_bytes())
    distance = (fingerprint ^ estimate_hash(mirror)).bit_count()
    if (proof != entry["proof"] or distance > 5 or
            abs(photo.width/photo.height - mirror.width/mirror.height) >= .02):
        return None
    photo.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
    pair = make_masks(entry, archive, photo)
    if pair is None:
        return None
    offset = ((SIZE-photo.width)//2, (SIZE-photo.height)//2)
    square = Image.new("RGB", (SIZE, SIZE), (127, 127, 127))
    square.paste(photo, offset)
    targets = []
    for target, point in pair[1]:
        _, meta, raw_mask, mask, _, _, _, _ = target
        padded = Image.new("L", (SIZE, SIZE))
        padded.paste(mask, offset)
        xy = tuple(a + b for a, b in zip(pixel(point, photo.size), offset, strict=True))
        runs, iou, restored = encode(padded, 48)
        if iou < .72 or not restored.getpixel(xy):
            return None
        targets.append(dict(mask=padded, raw=raw_mask, upstream=meta, anchor=xy,
                            runs=runs, codec_iou=iou, restored=restored))
    if len(targets) == 2:
        a, b = targets
        if a["restored"].getpixel(b["anchor"]) or b["restored"].getpixel(a["anchor"]):
            return None
    return photo, square, targets, offset, (digest(raw), digest(original), distance)


def absence_proposals(photo, targets, offset):
    union = np.logical_or.reduce([np.asarray(t[which]) > 0 for t in targets for which in ("mask","restored")])
    clear = distance_transform_edt(~union)
    permitted = np.zeros(union.shape, dtype=bool)
    x, y = offset
    permitted[y+10:y+photo.height-10, x+10:x+photo.width-10] = True
    permitted &= (clear >= 12) & (clear <= 45)
    priority = np.where(permitted, (clear-23)**2, np.inf)
    options = []
    for _ in range(4):
        y, x = np.unravel_index(np.argmin(priority), priority.shape)
        if not np.isfinite(priority[y,x]):
            break
        options.append([int(x),int(y)])
        priority[max(0,y-40):y+41,max(0,x-40):x+41] = np.inf
    return options


def scout(args, source_history=historical, quotas=(3, 2)):
    _, prior, signatures = source_history(args.repo)
    previous_ids = {r["photo_id"] for r in prior}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    authors = {author(r["source_rights"]["creator_profile"]) for r in prior}
    flickr = {r["source_rights"]["flickr_photo_id"] for r in prior}
    args.out.mkdir(parents=True, exist_ok=True)
    options = []
    counts = Counter()
    with ExitStack() as stack:
        archives = {}
        for entry in lines(args.receipt):
            if entry["status"] != "rights_verified":
                continue
            i, proof, split, family = (entry[k] for k in ("id","proof","split","family"))
            creator = author(proof["creator_profile"])
            credit, flickr_id = proof["credit_in_open_images"].casefold(), proof["flickr_photo_id"]
            if (i in previous_ids or creator in authors or credit in credits or flickr_id in flickr
                or counts[split,family] >= quotas[split == "held"]):
                continue
            if i[0] not in archives:
                archives[i[0]] = stack.enter_context(ZipFile(args.zips / f"{i[0]}.zip"))
            obj = prepare(entry,args.cache,archives[i[0]])
            if obj is None:
                continue
            photo, square, targets, offset, _ = obj
            signature = estimate_hash(photo)
            if min((signature ^ old).bit_count() for old in signatures) < 10:
                continue
            previous_ids.add(i)
            credits.add(credit)
            authors.add(creator)
            flickr.add(flickr_id)
            signatures.add(signature)
            counts[split,family] += 1
            write_image(square,args.out/f"{i}.png")
            for j,t in enumerate(targets):
                write_image(t["mask"],args.out/f"{i}-{j}.png")
            options.append(dict(entry=entry, proposed=absence_proposals(photo,targets,offset),
                                positive=[t["anchor"] for t in targets], quality=[t["codec_iou"] for t in targets]))
    write_jsonl(args.out/"options.jsonl", options)
    print(json.dumps({f"{k[0]}/{k[1]}":v for k,v in sorted(counts.items())}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("repo","zips","receipt","cache","out"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    scout(cli.parse_args())
