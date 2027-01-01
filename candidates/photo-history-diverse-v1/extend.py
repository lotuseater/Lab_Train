"""Qualify, build and verify the diverse photo-history training extension."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

from acquire_sources import history, stable

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "independent-photo-history-v1"))

from assets import absence_proposals, author, estimate_hash, lines, prepare, write_image, write_jsonl
from build_sequences import GAPS, build
from pack_photos import materialize
from verify import rows, verify

HERE = Path(__file__).resolve().parent
RELEASE = "photo-history-diverse-v1"


def annotations(index, photos):
    by_photo = defaultdict(list)
    with index.open() as stream:
        for row in csv.DictReader(stream):
            if row["ImageID"] in photos:
                by_photo[row["ImageID"]].append(row)
    return by_photo


def background_candidates(meta, archive, photo, offset, proposals):
    """Reject proposed points when any upstream instance covers the local patch."""
    x0, y0 = offset
    for other in meta:
        im = Image.open(io.BytesIO(archive.read(other["MaskPath"]))).convert("L")
        if abs(im.width / im.height - photo.width / photo.height) > .028:
            return []
        aligned = np.asarray(im.resize(photo.size, Image.Resampling.NEAREST))
        proposals = [(x, y) for x, y in proposals
                     if not aligned[y-y0-6:y-y0+7, x-x0-6:x-x0+7].any()]
        if not proposals:
            break
    return proposals


def scout(args):
    _, prior, hashes = history(args.repo)
    creators = {author(r["source_rights"]["creator_profile"]) for r in prior}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    items = [r for r in lines(args.receipt) if r["status"] == "rights_verified"]
    all_masks = annotations(args.zips.parent / "seg.csv", {r["id"] for r in items})
    args.out.mkdir(parents=True, exist_ok=True)
    found, counts = [], Counter()
    items.sort(key=lambda entry: (entry["family"] != "buildings", stable(entry["id"])))
    with ExitStack() as stack:
        zips = {}
        for entry in items:
            p, proof, category = (entry[key] for key in ("id", "proof", "visual_class"))
            cap = 18 if entry["family"] == "buildings" else args.max_per_class
            if counts[category] >= cap:
                continue
            creator = author(proof["creator_profile"])
            credit = proof["credit_in_open_images"].casefold()
            if creator in creators or credit in credits:
                continue
            if p[0] not in zips:
                zips[p[0]] = stack.enter_context(ZipFile(args.zips / f"{p[0]}.zip"))
            archive = zips[p[0]]
            prepared = prepare(entry, args.cache, archive)
            if prepared is None:
                continue
            photo, panel, targets, offset, _ = prepared
            fingerprint = estimate_hash(photo)
            if any((fingerprint ^ old).bit_count() < 10 for old in hashes):
                continue
            choices = absence_proposals(photo, targets, offset)
            choices = background_candidates(all_masks[p], archive, photo, offset, choices)
            if not choices:
                continue
            target, = targets
            creators.add(creator)
            credits.add(credit)
            hashes.add(fingerprint)
            counts[category] += 1
            write_image(panel, args.out / f"{p}.png")
            write_image(target["mask"], args.out / f"{p}-mask.png")
            found.append(dict(entry=entry, background_choices=choices, positive=target["anchor"],
                              codec_iou=target["codec_iou"]))
    found.sort(key=lambda opt: (opt["entry"]["family"], opt["entry"]["visual_class"], opt["entry"]["id"]))
    write_jsonl(args.out / "options.jsonl", found)
    print(json.dumps(dict(options=len(found), by_category=dict(sorted(counts.items())))))


def pack(args):
    selection = HERE / "selection.jsonl"
    if any(r["split"] != "train" or r["mask_count"] != 1 or "background" not in r for r in lines(selection)):
        raise ValueError("the release requires train-only single-instance selections with reviewed background")
    materialize(args.repo, args.zips, args.cache, args.assets, selection=selection,
                source_history=history, asset_id=f"{RELEASE}-assets")
    build(args.assets, args.out, args.frames, panel_id=RELEASE, splits=("train",))


def qualify(args):
    spec = json.loads((args.data / "MANIFEST.json").read_bytes())
    assert set(spec["files"]) == {"frames.jsonl.gz"} | {
        f"train/gap-{gap}/{table}.jsonl.gz"
        for gap in GAPS for table in ("inputs", "key", "controls")
    }
    assert {p.relative_to(args.data).as_posix() for p in args.data.rglob("*") if p.is_file()} == {
        "MANIFEST.json", *spec["files"]
    }
    report = verify(args, source_history=history, splits=("train",), masks_per_source=1)
    frame = {r["id"]: r for r in rows(args.data / "frames.jsonl.gz")}
    sources = {r["photo_id"]: r for r in lines(args.assets / "sources.jsonl")}
    selected = {r["id"]: r for r in lines(HERE / "selection.jsonl")}
    assert sources.keys() == selected.keys()
    pins, prior, _ = history(args.repo)
    for make_key in (
        lambda r: r["photo_id"],
        lambda r: author(r["source_rights"]["creator_profile"]),
        lambda r: r["source_rights"]["credit_in_open_images"].casefold(),
        lambda r: r["source_rights"]["flickr_photo_id"],
        lambda r: r["archive_jpeg_sha256"],
        lambda r: r["image_sha256"],
    ):
        current = {make_key(r) for r in sources.values()}
        assert len(current) == len(sources) and not current.intersection(map(make_key, prior))
    upstream = annotations(args.zips.parent / "seg.csv", sources)
    with ExitStack() as stack:
        masks = {}
        for p, source in sources.items():
            assert source["split"] == "train" and source["background"]["checked_masks"] == len(upstream[p])
            assert source["background"]["checked_masks"] >= 1
            if p[0] not in masks:
                masks[p[0]] = stack.enter_context(ZipFile(args.zips / f"{p[0]}.zip"))
            w, h = source["crop_size"]
            x0, y0 = source["offset"]
            x, y = source["background"]["anchor"]
            assert 10 <= x - x0 < w - 10 and 10 <= y - y0 < h - 10
            for r in upstream[p]:
                with Image.open(io.BytesIO(masks[p[0]].read(r["MaskPath"]))) as im:
                    assert abs(im.width / im.height - w / h) <= .028
                    aligned = im.convert("L").resize((w, h), Image.Resampling.NEAREST)
                    patch = aligned.crop((x-x0-6, y-y0-6, x-x0+7, y-y0+7))
                    assert patch.getbbox() is None
    for gap in GAPS:
        path = args.data / "train" / f"gap-{gap}"
        for row in rows(path / "inputs.jsonl.gz"):
            target = frame[row["frames"][-1]]["photo_id"]
            distractors = {frame[f]["photo_id"] for f in row["frames"][2:-1]}
            assert len(distractors) == gap and target not in distractors
        keys = rows(path / "key.jsonl.gz")
        language_and_status = Counter((r["language"], r["answer"]["status"]) for r in keys)
        assert language_and_status == {
            (language, status): 2 * len(sources)
            for language in ("en", "uk") for status in ("outlined", "target_absent")
        }
    report.update(source_photo_classes=dict(Counter(r["visual_class"] for r in selected.values())),
                  train_groups=dict(Counter(r["family"] for r in selected.values())),
                  compared_historical_worlds=len(prior), compared_historical_pins=sorted(pins),
                  held_rows=0, distinct_distractors=list(GAPS))
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    scout_cli = modes.add_parser("scout")
    pack_cli = modes.add_parser("pack")
    verify_cli = modes.add_parser("verify")
    for parser, names in (
        (scout_cli, ("repo", "zips", "receipt", "cache", "out")),
        (pack_cli, ("repo", "zips", "cache", "assets", "out", "frames")),
        (verify_cli, ("repo", "zips", "assets", "data", "frames", "tokenizer", "encoder")),
    ):
        for name in names:
            parser.add_argument(f"--{name}", type=Path, required=True)
    scout_cli.add_argument("--max-per-class", type=int, default=3)
    args = cli.parse_args()
    if args.mode == "scout":
        scout(args)
    elif args.mode == "pack":
        pack(args)
    else:
        print(json.dumps(qualify(args), indent=2, sort_keys=True))
