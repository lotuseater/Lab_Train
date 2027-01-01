"""Assemble the selected photo corpus from Open Images releases and Flickr rights evidence."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from html import unescape
import io
import json
from pathlib import Path
import re
from urllib.parse import urlparse
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from selection import CATS, OTHER, TARGET_TREE, TREE_BOX, TREES

PHOTO_LICENSE = "https://creativecommons.org/licenses/by/2.0/"
LABEL_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
MIRROR = "https://open-images-dataset.s3.amazonaws.com/validation"
MASK_ZIP = "https://storage.googleapis.com/openimages/v5/validation-masks"
INK = (255, 40, 183)
STROKE = 2


def require(condition, cause):
    if not condition:
        raise ValueError(cause)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def image_bytes(im):
    blob = io.BytesIO()
    im.save(blob, "PNG", optimize=True)
    return blob.getvalue()


def write_image(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = image_bytes(im)
    path.write_bytes(data)
    return digest(data)


def rights(row, html):
    photo_id = urlparse(row["OriginalLandingURL"]).path.strip("/").split("/")[-1]
    graphs = [json.loads(m).get("@graph", []) for m in
              re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html.decode(), re.S)]
    photo = [item for g in graphs for item in g if item.get("@type") == "ImageObject"
             and item.get("acquireLicensePage", "").rstrip("/").endswith("/" + photo_id)]
    require(len(photo) == 1 and photo[0]["license"] == row["License"] == PHOTO_LICENSE,
            f"unverified source license for {photo_id}")
    require(re.search(r'"contentType":0,"license":4,"isVideo":false', html.decode()) is not None,
            f"source did not identify a CC BY still photograph for {photo_id}")
    photo = photo[0]
    return {"flickr_photo_id": photo_id, "license": PHOTO_LICENSE, "page": photo["acquireLicensePage"],
            "page_sha256": digest(html), "creator_profile": photo["creator"]["url"],
            "creator": unescape(photo["creator"]["name"]),
            "credit_in_open_images": unescape(row["Author"]), "title": unescape(row["Title"]),
            "flickr_photo": photo["contentUrl"]}


def ring(mask):
    padding = ImageOps.expand(mask, border=STROKE, fill=0)
    core = padding.filter(ImageFilter.MinFilter(2 * STROKE + 1))
    return ImageChops.subtract(mask, core.crop((STROKE, STROKE, STROKE + mask.width, STROKE + mask.height)))


def outline(rgb, mask):
    return Image.composite(Image.new("RGB", rgb.size, INK), rgb, ring(mask))


def estimate_hash(im):
    sample = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    return sum((sample.getpixel((x, y)) > sample.getpixel((x + 1, y))) << (8*y+x)
               for y in range(8) for x in range(8))


def locate_masks(image_id, class_id, all_masks):
    return [r for r in all_masks[image_id] if r["LabelName"] == class_id]


def make_dataset(input_dir, output):
    metadata = {r["ImageID"]: r for r in csv.DictReader((input_dir / "images.csv").open())}
    seg, boxes = defaultdict(list), defaultdict(list)
    for r in csv.DictReader((input_dir / "seg.csv").open()):
        seg[r["ImageID"]].append(r)
    for r in csv.DictReader((input_dir / "bbox.csv").open()):
        boxes[r["ImageID"]].append(r)

    photos, labels, review, examples = [], [], [], defaultdict(list)
    for pic in sorted(CATS.keys() | OTHER.keys() | TREES.keys()):
        source = metadata[pic]
        proof = rights(source, (input_dir / "rights-pages" / f"{pic}.html").read_bytes())
        split, family = (CATS.get(pic) or OTHER.get(pic) or TREES[pic])[:2]
        group = f"oi-flickr-{proof['flickr_photo_id']}"
        prefix = f"{split}/images/{pic}.png"
        blob = (input_dir / "originals" / f"{pic}.jpg").read_bytes()
        original = ImageOps.exif_transpose(Image.open(io.BytesIO(blob))).convert("RGB")
        require(source["Rotation"] == "0.0" and original.width > 0 and original.height > 0, "unexpected orientation")
        reference = ImageOps.exif_transpose(Image.open(input_dir / "flickr-pixels" / f"{pic}.jpg")).convert("RGB")
        rights_distance = (estimate_hash(original) ^ estimate_hash(reference)).bit_count()
        require(abs(original.width/reference.width - original.height/reference.height) < .02
                and rights_distance <= 5, f"Flickr and Open Images appearance differs for {pic}")
        rgb = original.copy()
        rgb.thumbnail((448, 448), Image.Resampling.LANCZOS)
        photos.append({"photo_id": pic, "split": split, "scene_family": family, "source_group": group,
                       "source_rights": proof, "orientation": "upright", "source_size": original.size,
                       "open_images_archive_url": f"{MIRROR}/{pic}.jpg", "archive_jpeg_sha256": digest(blob),
                       "flickr_jpeg_sha256": digest((input_dir / "flickr-pixels" / f"{pic}.jpg").read_bytes()),
                       "flickr_mirror_dhash_distance": rights_distance,
                       "image": prefix, "image_sha256": write_image(rgb, output / prefix),
                       "size": rgb.size, "image_dhash64": f"{estimate_hash(rgb):016x}"})
        targets, prompts = {}, []

        def register(label, category, mask, extra):
            key = f"{pic}-{label}"
            path = f"{split}/masks/{key}.png"
            targets[label] = key
            labels.append({"target_id": key, "photo_id": pic, "category": category, "scope": label,
                           "mask": path, "mask_sha256": write_image(mask, output / path),
                           "outline_png_sha256": digest(image_bytes(outline(rgb, mask))), **extra})

        def upstream_mask(label, category, category_id, i):
            row = locate_masks(pic, category_id, seg)[i]
            with ZipFile(input_dir / "zips" / f"{pic[0]}.zip") as z:
                mask_bytes = z.read(row["MaskPath"])
            im = Image.open(io.BytesIO(mask_bytes)).convert("L")
            require(abs(im.width / im.height - original.width / original.height) < .028,
                    f"mask aspect mismatch for {pic}")
            mask = im.point(lambda v: 255 if v else 0).resize(rgb.size, Image.Resampling.NEAREST)
            register(label, category, mask, {"annotation": "open-images-instance-mask",
                     "annotation_license": LABEL_LICENSE, "upstream_mask_sha256": digest(mask_bytes),
                     "upstream_mask_zip": f"{MASK_ZIP}/validation-masks-{pic[0]}.zip",
                     "upstream": row, "transform": "nonzero foreground then nearest-neighbor resize"})
            return mask

        if pic in CATS:
            _, _, left, right = CATS[pic]
            a = upstream_mask("cat-left", "cat", "/m/01yrx", left)
            b = upstream_mask("cat-right", "cat", "/m/01yrx", right)
            overlap = ImageChops.multiply(a, b).histogram()[255]
            require(overlap < min(a.histogram()[255], b.histogram()[255])*.04, f"overlapping cat masks: {pic}")
            prompts += [("cat-left", "outlined", "Outline the cat on the left.", "Обведіть кота ліворуч."),
                        ("cat-right", "outlined", "Outline the cat on the right.", "Обведіть кота праворуч."),
                        ("cat-unspecified", "ambiguous_target", "Outline the cat.", "Обведіть кота."),
                        ("dog-front", "target_absent", "Outline the dog closest to the camera.",
                         "Обведіть собаку найближче до камери.")]
            review.append({"photo_id": pic, "verified": "visually reviewed both cat-instance masks in situ; two distinct cats; no dog seen"})
        elif pic in TREES:
            _, _, scope, default_index, points, anchors = TREES[pic]
            category_id, index = TREE_BOX.get(pic, ("/m/07j7r", default_index))
            annotated = [r for r in boxes[pic] if r["LabelName"] == category_id and r["IsGroupOf"] == r["IsDepiction"] == "0"][index]
            mask = Image.new("L", rgb.size)
            ImageDraw.Draw(mask).polygon(points, fill=255)
            label = "tree-" + scope
            register(label, "tree", mask, {"annotation": "manual-coarse-polygon", "points": points,
                     "independent_bbox_annotation": annotated, "bbox_license": LABEL_LICENSE,
                     "review_points": anchors})
            en, uk = TARGET_TREE[pic]
            prompts += [(label, "outlined", f"Outline the {en}.", f"Обведіть {uk}."),
                        ("cat-left", "target_absent", "Outline the cat on the left.", "Обведіть кота ліворуч."),
                        ("cat-right", "target_absent", "Outline the cat on the right.", "Обведіть кота праворуч.")]
            review.append({"photo_id": pic, "verified": "visible tree scope checked on photograph; independent Open Images category box supports the referent; no cat seen"})
        else:
            _, _, category_id, index, category, en, uk = OTHER[pic]
            label = "dog-front" if category == "dog" else "flower-specified"
            upstream_mask(label, category, category_id, index)
            en_full = "Outline the dog closest to the camera." if category == "dog" else f"Outline the {en}."
            uk_full = "Обведіть собаку найближче до камери." if category == "dog" else f"Обведіть {uk}."
            unspec = ("Outline the dog.", "Обведіть собаку.") if category == "dog" else ("Outline the flower.", "Обведіть квітку.")
            prompts += [(label, "outlined", en_full, uk_full), (category+"-unspecified", "ambiguous_target", *unspec),
                        ("cat-left", "target_absent", "Outline the cat on the left.", "Обведіть кота ліворуч.")]
            review.append({"photo_id": pic, "verified": f"visually reviewed one {category} instance mask; multiple visible candidates of that class; no cat seen"})
        for kind, status, en, uk in prompts:
            for lang, prompt in (("en", en), ("uk", uk)):
                uid = f"{pic}-{kind}-{lang}"
                examples[split].append(({"id": uid, "image": prefix, "prompt": prompt},
                                        {"id": uid, "language": lang, "photo_id": pic, "group_id": group,
                                         "status": status, "target_id": targets[kind] if status == "outlined" else None}))

    def write_jsonl(path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows))
    for split, rows in examples.items():
        write_jsonl(output / split / "input.jsonl", (r[0] for r in rows))
        write_jsonl(output / split / "key.jsonl", (r[1] for r in rows))
        write_jsonl(output / split / "targets.jsonl", (l for l in labels if l["mask"].startswith(split+"/")))
    write_jsonl(output / "sources.jsonl", photos)
    write_jsonl(output / "review.jsonl", review)
    names = {"images.csv": "https://storage.googleapis.com/openimages/2018_04/validation/validation-images-with-rotation.csv",
             "seg.csv": "https://storage.googleapis.com/openimages/v5/validation-annotations-object-segmentation.csv",
             "bbox.csv": "https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv"}
    manifest = {"upstream": [{"url": url, "sha256": digest((input_dir / name).read_bytes())} for name, url in names.items()],
                "photos": len(photos), "instances": len(labels),
                "split_counts": {k: dict(Counter(x[1]["status"] for x in v)) for k, v in examples.items()},
                "edit": {"mode": "inward binary boundary stroke", "radius_px": STROKE, "sRGB": INK}}
    records = ["sources.jsonl", "review.jsonl"]
    records += [f"{split}/{name}.jsonl" for split in ("train", "held") for name in ("input", "key", "targets")]
    manifest["records_sha256"] = {name: digest((output / name).read_bytes()) for name in records}
    (output / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("inputs", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    make_dataset(args.inputs, args.output)
