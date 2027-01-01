"""Train-only small adjacent photo groups with original-mask provenance."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME.parent / "real-photo-point-authority-v2"))
from acquire import author, lines
from pack import GRID, PROMPTS, digest, estimate_hash, image_bytes, make_masks, normalize, outline, pixel, plate, rights, write_image, write_jsonl

PINS = {
    "450": ("16ae203061e5404b5640017f37b4d0c40945f677", "real-photo-referents-v1"),
    "452": ("36e37729515fc9757e29dbe62e5e433c10686aee", "real-photo-referents-v2"),
    "467": ("934943c705f48eda573c00b12cb4cb4b10bc3d60", "real-photo-point-authority-v2"),
}
PIN_PILOT = "934943c705f48eda573c00b12cb4cb4b10bc3d60"


def git_read(repo, rev, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{rev}:{path}"])


def previous(repo):
    pins, records = {}, []
    for label, (rev, name) in PINS.items():
        path = f"candidates/{name}/data/sources.jsonl"
        blob = git_read(repo, rev, path)
        pins[label] = {"commit": rev, "path": path, "sha256": digest(blob)}
        records.extend(json.loads(line) for line in blob.splitlines())
    signatures = {int(r["image_dhash64"], 16) for r in records}
    path = "candidates/real-photo-pilot-20261230/images"
    filenames = subprocess.check_output(
        ["git", "-C", str(repo), "ls-tree", "-r", "--name-only", PIN_PILOT, "--", path],
        text=True).splitlines()
    blobs = {}
    for filename in sorted(f for f in filenames if f.endswith(".jpg")):
        blob = git_read(repo, PIN_PILOT, filename)
        signatures.add(estimate_hash(plate(blob)))
        blobs[filename] = digest(blob)
    if not blobs:
        raise ValueError("missing earlier pilot photos")
    pins["pilot"] = {"commit": PIN_PILOT, "files": blobs}
    return pins, records, signatures


def candidate(entry, cache, archive):
    i = entry["id"]
    original = (cache / f"{i}.jpg").read_bytes()
    reference = (cache / f"{i}.flickr.jpg").read_bytes()
    photo, flickr = plate(original), plate(reference)
    actual = rights(entry["source"], (cache / f"{i}.html").read_bytes())
    if actual != entry["proof"]:
        raise ValueError(f"rights drift: {i}")
    distance = (estimate_hash(photo) ^ estimate_hash(flickr)).bit_count()
    if distance > 5 or abs(photo.width / photo.height - flickr.width / flickr.height) >= .02:
        return None
    photo.thumbnail((448, 448), Image.Resampling.LANCZOS)
    pair = make_masks(entry, archive, photo)
    if pair is None:
        return None
    _, targets = pair
    first, second = [target[0][4] for target in targets]
    small = min(first.mean(), second.mean())
    gap = float(distance_transform_edt(~first)[second].min())
    if not (.008 <= small < .05 and gap <= 28):
        return None
    support = first | second | np.asarray(targets[0][0][7], dtype=bool) | np.asarray(targets[1][0][7], dtype=bool)
    clear = distance_transform_edt(~support)
    margin = max(8, round(max(photo.size) * .023))
    available = (clear >= margin) & (clear <= 40)
    available[:margin, :] = available[-margin:, :] = False
    available[:, :margin] = available[:, -margin:] = False
    return photo, targets, (digest(original), digest(reference), distance), gap, clear, available


def scout(args):
    _, prior, hashes = previous(args.repo)
    ids = {r["photo_id"] for r in prior}
    creators = {author(r["source_rights"]["creator_profile"]) for r in prior}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    args.out.mkdir(parents=True, exist_ok=True)
    options = []
    buckets = set()
    candidates = [(row, receipt.parent / "cache") for receipt in args.receipt for row in lines(receipt)
                  if row["status"] == "rights_verified" and row.get("split") == "train"]
    with ExitStack() as stack:
        archives = {}
        for entry, cache in candidates:
            i, proof = entry["id"], entry["proof"]
            creator, credit = author(proof["creator_profile"]), proof["credit_in_open_images"].casefold()
            if i in ids or creator in creators or credit in credits or entry["bucket"] in buckets:
                continue
            if i[0] not in archives:
                archives[i[0]] = stack.enter_context(ZipFile(args.zips / f"{i[0]}.zip"))
            details = candidate(entry, cache, archives[i[0]])
            if details is None:
                continue
            photo, targets, _, gap, clear, available = details
            image_hash = estimate_hash(photo)
            if min((image_hash ^ old).bit_count() for old in hashes) < 10:
                continue
            if not available.any():
                continue
            hashes.add(image_hash)
            ids.add(i)
            creators.add(creator)
            credits.add(credit)
            buckets.add(entry["bucket"])
            write_image(photo, args.out / f"{i}.png")
            for j, (target, _) in enumerate(targets):
                write_image(target[3], args.out / f"{i}-{j}.png")
            filled = np.where(available, (clear - 20)**2, np.inf)
            points = []
            for _ in range(4):
                y, x = np.unravel_index(np.argmin(filled), filled.shape)
                if not np.isfinite(filled[y, x]):
                    break
                points.append([int(x), int(y)])
                filled[max(0, y-42):y+43, max(0, x-42):x+43] = np.inf
            options.append(dict(entry=entry, cache=str(cache), gap=gap,
                                coverage=[float(t[0][4].mean()) for t in targets], proposals=points))
    write_jsonl(args.out / "options.jsonl", options)
    print(json.dumps({"eligible": len(options), "families": dict(Counter(o["entry"]["family"] for o in options))}))


def pack(args):
    if args.cache is None:
        raise ValueError("--pack requires --cache")
    pins, prior, signatures = previous(args.repo)
    old_ids = {r["photo_id"] for r in prior}
    old_originals = {r["archive_jpeg_sha256"] for r in prior}
    old_flickr = {r["source_rights"]["flickr_photo_id"] for r in prior}
    names = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    authors = {author(r["source_rights"]["creator_profile"]) for r in prior}
    chosen = lines(HOME / "selection.jsonl")
    chosen_ids = {r["id"] for r in chosen}
    metadata = defaultdict(list)
    index_path = args.zips.parent / "seg.csv"
    with index_path.open() as table:
        for row in csv.DictReader(table):
            if row["ImageID"] in chosen_ids:
                metadata[row["ImageID"]].append(row)
    sources, mask_rows, inputs, answers = [], [], [], []
    rejected_backgrounds = {}
    with ExitStack() as stack:
        archives = {}
        for entry in chosen:
            i = entry["id"]
            if i[0] not in archives:
                archives[i[0]] = stack.enter_context(ZipFile(args.zips / f"{i[0]}.zip"))
            archive = archives[i[0]]
            details = candidate(entry, args.cache, archive)
            if details is None:
                raise ValueError(f"reviewed candidate no longer qualifies: {i}")
            photo, targets, (original, flickr_image, mirror_distance), gap, _, eligible = details
            proof = entry["proof"]
            creator = author(proof["creator_profile"])
            credit, flickr_id = proof["credit_in_open_images"].casefold(), proof["flickr_photo_id"]
            signature = estimate_hash(photo)
            if (i in old_ids or creator in authors or credit in names or original in old_originals
                or flickr_id in old_flickr or min((signature ^ h).bit_count() for h in signatures) < 10):
                raise ValueError(f"photo/creator overlap: {i}")
            old_ids.add(i)
            authors.add(creator)
            names.add(credit)
            old_originals.add(original)
            old_flickr.add(flickr_id)
            signatures.add(signature)
            path = f"train/images/{i}.png"
            source = dict(photo_id=i, split="train", family=entry["family"], image=path, size=photo.size,
                          image_sha256=write_image(photo, args.out / path), source_rights=proof,
                          archive_jpeg_sha256=original, flickr_jpeg_sha256=flickr_image,
                          flickr_mirror_dhash_distance=mirror_distance, image_dhash64=f"{signature:016x}",
                          nearest_pair_gap_pixels=gap)
            options = []
            for number, (target, point) in enumerate(targets):
                _, upstream, raw_mask, mask, binary, runs, iou, _ = target
                k = f"{i}-{number}"
                relative = f"train/masks/{k}.png"
                mask_rows.append(dict(target_id=k, photo_id=i, mask=relative, point=point,
                    mask_sha256=write_image(mask, args.out / relative), area=float(binary.mean()),
                    upstream=upstream, upstream_mask_sha256=digest(raw_mask), codec_iou=iou,
                    edit_sha256=digest(image_bytes(outline(photo, mask)))))
                options.append((point, k, {"status": "outlined", "runs": runs}))
            if review := entry.get("reviewed_background"):
                x, y = review["pixel"]
                point = normalize((x, y), photo.size)
                if pixel(point, photo.size) != (x, y) or not eligible[y, x]:
                    raise ValueError(f"background point lacks target clearance: {i}")
                checked_masks = 0
                conflict = False
                for m in metadata[i]:
                    raw = archive.read(m["MaskPath"])
                    gray = Image.open(io.BytesIO(raw)).convert("L")
                    if abs(gray.width / gray.height - photo.width / photo.height) > .028:
                        conflict = True
                        break
                    checked_masks += 1
                    aligned = np.asarray(gray.resize(photo.size, Image.Resampling.NEAREST)) > 0
                    if aligned[y-6:y+7, x-6:x+7].any():
                        conflict = True
                        break
                if conflict or checked_masks < 2:
                    rejected_backgrounds[i] = "overlap or unverified clearance against another annotation"
                else:
                    options.append((point, None, {"status": "target_absent"}))
                    source["background_review"] = {**review, "aligned_masks_checked": checked_masks}
            sources.append(source)
            for lang, prompt in PROMPTS.items():
                for number, (point, target, answer) in enumerate(options):
                    key = f"small13727-{i}-{lang}-{number}"
                    inputs.append(dict(id=key, image=path, anchor=point, prompt=prompt))
                    answers.append(dict(id=key, photo_id=i, language=lang, pair_group=f"{i}-{lang}",
                                        target_id=target, answer=answer))
    for name, rows in [("sources", sources), ("train/masks", mask_rows), ("train/inputs", inputs),
                       ("train/targets", answers)]:
        write_jsonl(args.out / f"{name}.jsonl", rows)
    files = {p.relative_to(args.out).as_posix(): digest(p.read_bytes())
             for p in sorted(args.out.rglob("*")) if p.is_file() and p.name != "MANIFEST.json"}
    manifest = dict(id="real-photo-small-adjacent-v1", split="train-only", grid=GRID,
                    native_min_restored_iou=.72, small_mask_max_coverage=.05, max_pair_gap_pixels=28,
                    upstream_annotation_index_sha256=digest(index_path.read_bytes()),
                    selection_sha256=digest((HOME / "selection.jsonl").read_bytes()),
                    earlier_photo_screen=pins, files=files, rejected_backgrounds=rejected_backgrounds)
    (args.out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    print(json.dumps(dict(photos=len(sources), masks=len(mask_rows), rows=len(inputs),
                          background_rejected=rejected_backgrounds), sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, required=True)
    cli.add_argument("--zips", type=Path, required=True)
    cli.add_argument("--receipt", type=Path, action="append")
    cli.add_argument("--cache", type=Path)
    cli.add_argument("--pack", action="store_true")
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    (pack if args.pack else scout)(args)
