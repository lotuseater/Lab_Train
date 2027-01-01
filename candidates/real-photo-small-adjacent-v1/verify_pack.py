"""Verify small-object contrasts, original mask lineage and deployed token dose."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import io
from itertools import combinations
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from build_pack import HOME, GRID, PROMPTS, author, digest, estimate_hash, image_bytes, lines, outline, pixel, previous


def mask_from(path, size, sha):
    blob = path.read_bytes()
    assert digest(blob) == sha
    im = Image.open(io.BytesIO(blob))
    assert im.mode == "L" and im.size == size
    raw = np.asarray(im)
    assert set(np.unique(raw)) == {0, 255}
    return im, raw > 0


def verify(repo, root, zips):
    manifest = json.loads((root / "MANIFEST.json").read_text())
    assert manifest["split"] == "train-only" and manifest["grid"] == GRID
    assert not (root / "held").exists()
    files = {f.relative_to(root).as_posix(): digest(f.read_bytes())
             for f in root.rglob("*") if f.is_file() and f.name != "MANIFEST.json"}
    assert files == manifest["files"]
    assert digest((HOME / "selection.jsonl").read_bytes()) == manifest["selection_sha256"]
    pins, prior, prior_hashes = previous(repo)
    assert pins == manifest["earlier_photo_screen"]
    prior_ids = {r["photo_id"] for r in prior}
    credits = {r["source_rights"]["credit_in_open_images"].casefold() for r in prior}
    authors = {author(r["source_rights"]["creator_profile"]) for r in prior}
    flickr = {r["source_rights"]["flickr_photo_id"] for r in prior}
    originals = {r["archive_jpeg_sha256"] for r in prior}
    sources = {r["photo_id"]: r for r in lines(root / "sources.jsonl")}
    selected = {r["id"]: r for r in lines(HOME / "selection.jsonl")}
    assert sources.keys() == selected.keys() and not sources.keys() & prior_ids

    mask_paths = defaultdict(list)
    table = zips.parent / "seg.csv"
    assert digest(table.read_bytes()) == manifest["upstream_annotation_index_sha256"]
    with table.open() as src:
        for row in csv.DictReader(src):
            if row["ImageID"] in sources:
                mask_paths[row["ImageID"]].append(row)
    with (zips.parent / "labels.csv").open() as src:
        verified = {(r["ImageID"], r["LabelName"]) for r in csv.DictReader(src)
                    if r["ImageID"] in sources and r["Source"] == "verification" and r["Confidence"] == "1"}
    photos, hashes = {}, []
    for i, source in sources.items():
        r = source["source_rights"]
        credit, creator, photo_id = r["credit_in_open_images"].casefold(), author(r["creator_profile"]), r["flickr_photo_id"]
        assert credit not in credits and creator not in authors and photo_id not in flickr
        assert source["archive_jpeg_sha256"] not in originals
        credits.add(credit)
        authors.add(creator)
        flickr.add(photo_id)
        originals.add(source["archive_jpeg_sha256"])
        assert r == selected[i]["proof"] and r["license"] == "https://creativecommons.org/licenses/by/2.0/"
        assert source["flickr_mirror_dhash_distance"] <= 5 and source["split"] == "train"
        im = Image.open(root / source["image"])
        assert im.mode == "RGB" and list(im.size) == source["size"]
        h = estimate_hash(im)
        assert h == int(source["image_dhash64"], 16)
        photos[i] = im
        hashes.append(h)
    min_to_frozen = min((a ^ b).bit_count() for a in hashes for b in prior_hashes)
    min_within = min((a ^ b).bit_count() for a, b in combinations(hashes, 2))
    assert min(min_to_frozen, min_within) >= 10

    masks, groups, checks = {}, defaultdict(list), Counter()
    for row in lines(root / "train/masks.jsonl"):
        i = row["photo_id"]
        photo = photos[i]
        up = row["upstream"]
        assert up in mask_paths[i] and (i, up["LabelName"]) in verified
        with ZipFile(zips / f"{i[0]}.zip") as archive:
            original = archive.read(up["MaskPath"])
        assert digest(original) == row["upstream_mask_sha256"]
        raw = Image.open(io.BytesIO(original)).convert("L").resize(photo.size, Image.Resampling.NEAREST)
        mask, positive = mask_from(root / row["mask"], photo.size, row["mask_sha256"])
        assert np.array_equal(np.asarray(raw) > 0, positive)
        assert abs(positive.mean() - row["area"]) < 1e-12
        stroke = image_bytes(outline(photo, mask))
        assert digest(stroke) == row["edit_sha256"]
        edited = np.asarray(Image.open(io.BytesIO(stroke)))
        h, w = positive.shape
        padded = np.pad(positive, 2)
        inner = np.ones(positive.shape, dtype=bool)
        for y in range(5):
            for x in range(5):
                inner &= padded[y:y+h, x:x+w]
        boundary = positive & ~inner
        assert np.array_equal(np.asarray(photo)[~boundary], edited[~boundary])
        assert (edited[boundary] == [255, 40, 183]).all()
        checks["protected_pixels"] += int((~boundary).sum())
        checks["small_source_masks"] += int(positive.mean() < .05)
        masks[row["target_id"]] = row, mask, positive
        groups[i].append(row["target_id"])
    ious = []
    for i, targets in groups.items():
        a, b = [masks[t] for t in targets]
        assert a[0]["upstream"]["LabelName"] == b[0]["upstream"]["LabelName"]
        assert min(a[2].mean(), b[2].mean()) < .05
        gap = float(distance_transform_edt(~a[2])[b[2]].min())
        assert gap <= 28 and abs(gap - sources[i]["nearest_pair_gap_pixels"]) < 1e-9
        for t in targets:
            ious.append(masks[t][0]["codec_iou"])

    paired = defaultdict(list)
    inputs, targets = (lines(root / f"train/{name}.jsonl") for name in ("inputs", "targets"))
    assert len({r["id"] for r in inputs}) == len(inputs)
    for inp, row in zip(inputs, targets, strict=True):
        i = row["photo_id"]
        photo = photos[i]
        assert set(inp) == {"id", "image", "anchor", "prompt"} and inp["id"] == row["id"]
        assert inp["image"] == sources[i]["image"] and inp["prompt"] == PROMPTS[row["language"]]
        x, y = pixel(inp["anchor"], photo.size)
        masks_on_photo = groups[i]
        matched = row["target_id"]
        paired[row["pair_group"]].append((inp["anchor"], matched))
        if matched is None:
            assert row["answer"] == {"status": "target_absent"}
            review = sources[i]["background_review"]
            assert [x, y] == review["pixel"] and len(mask_paths[i]) == review["aligned_masks_checked"]
            for t in masks_on_photo:
                m = masks[t][1].resize((GRID, GRID), Image.Resampling.BOX).point(lambda b: 255 if b >= 128 else 0)
                assert not m.resize(photo.size, Image.Resampling.NEAREST).getpixel((x, y))
            with ZipFile(zips / f"{i[0]}.zip") as archive:
                for meta in mask_paths[i]:
                    im = Image.open(io.BytesIO(archive.read(meta["MaskPath"]))).convert("L")
                    im = np.asarray(im.resize(photo.size, Image.Resampling.NEAREST)) > 0
                    assert not im[y-6:y+7, x-6:x+7].any()
            checks["background_rows"] += 1
            continue
        detail, mask, full = masks[matched]
        assert detail["photo_id"] == i and inp["anchor"] == detail["point"]
        runs = row["answer"]["runs"]
        assert row["answer"]["status"] == "outlined" and sum(runs) == GRID * GRID
        assert runs[0] >= 0 and all(isinstance(k, int) and k > 0 for k in runs[1:])
        decoded = np.repeat(np.arange(len(runs)) % 2, runs).reshape((GRID, GRID)).astype(bool)
        assert np.array_equal(decoded, np.asarray(mask.resize((GRID, GRID), Image.Resampling.BOX)) >= 128)
        restored = np.asarray(Image.fromarray(decoded.astype(np.uint8)).resize(photo.size, Image.Resampling.NEAREST)) > 0
        assert full[y, x] and restored[y, x]
        iou = np.logical_and(full, restored).sum() / np.logical_or(full, restored).sum()
        assert iou >= .72 and abs(iou - detail["codec_iou"]) < 1e-9
        other = next(t for t in masks_on_photo if t != matched)
        _, other_mask, alternate = masks[other]
        other_grid = other_mask.resize((GRID, GRID), Image.Resampling.BOX).point(lambda b: 255 if b >= 128 else 0)
        assert not alternate[y, x] and not other_grid.resize(photo.size, Image.Resampling.NEAREST).getpixel((x, y))
        checks["positive_rows"] += 1
        checks["small_positive_rows"] += int(full.mean() < .05)
    for rows in paired.values():
        assert len({tuple(p) for p, _ in rows}) == len(rows)
        assert len({target for _, target in rows if target}) == 2
    report = dict(checks, photos=len(sources), source_masks=len(masks), iou_min=min(ious),
                  iou_mean=float(np.mean(ious)), min_dhash_to_earlier=min_to_frozen,
                  min_dhash_within=min_within, bilingual_point_groups=len(paired))
    return report, targets


def token_dose(targets, tokenizer, encoder):
    tok_sha = digest((tokenizer / "tokenizer.json").read_bytes())
    assert tok_sha == "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
    texts = [{"prompt": json.dumps(r["answer"], separators=(",", ":"), sort_keys=True)} for r in targets]
    output = subprocess.run([encoder, tokenizer], check=True, text=True, capture_output=True,
                            input="".join(json.dumps(r) + "\n" for r in texts))
    rows = defaultdict(list)
    for row, result in zip(targets, output.stdout.splitlines(), strict=True):
        rows[row["answer"]["status"]].append(len(json.loads(result)))
    return {"tokenizer_sha256": tok_sha, "counts": {
        status: {"rows": len(v), "tokens": sum(v), "with_one_eos": sum(v) + len(v),
                 "max_tokens": max(v), "mean_tokens": sum(v) / len(v)} for status, v in rows.items()}}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("repo", "data", "zips", "tokenizer", "encoder"):
        cli.add_argument(f"--{field}", type=Path, required=True)
    args = cli.parse_args()
    report, targets = verify(args.repo, args.data, args.zips)
    report["token_dose"] = token_dose(targets, args.tokenizer, args.encoder)
    print(json.dumps(report, indent=2, sort_keys=True))
