"""Independently check visual binding, paired histories and exact answer dose."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations, permutations, product
from pathlib import Path
from zipfile import ZipFile
import gzip
import io
import json
import subprocess

import numpy as np
from PIL import Image

from assets import digest, estimate_hash, historical, lines
from build_sequences import GAPS


def rows(path):
    return [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]


def mask_answer(mask, answer):
    runs = answer["runs"]
    assert len(runs) > 1 and runs[0] >= 0 and all(isinstance(x,int) and x > 0 for x in runs[1:])
    assert answer["status"] == "outlined" and sum(runs) == 48**2
    compact = np.repeat(np.arange(len(runs)) % 2,runs).reshape((48,48)).astype(bool)
    assert np.array_equal(compact,np.asarray(mask.resize((48,48),Image.Resampling.BOX)) >= 128)
    restored = np.asarray(Image.fromarray(compact.astype(np.uint8)).resize(mask.size,Image.Resampling.NEAREST)) > 0
    gold = np.asarray(mask) > 0
    return restored, float(np.logical_and(restored,gold).sum()/np.logical_or(restored,gold).sum())


def verify(args, source_history=historical, splits=("train","held"), masks_per_source=2):
    spec = json.loads((args.data/"MANIFEST.json").read_text())
    raw_assets = (args.assets/"MANIFEST.json").read_bytes()
    assets = json.loads(raw_assets)
    assert digest(raw_assets) == spec["asset_manifest_sha256"]
    for name, sha in assets["files"].items():
        assert digest((args.assets/name).read_bytes()) == sha
    for name, item in spec["files"].items():
        path = args.data/name
        assert digest(path.read_bytes()) == item["sha256"] and len(rows(path)) == item["rows"]
    pins, old, earlier = source_history(args.repo)
    assert pins == assets["previous_pins"]
    previous_id = {s["photo_id"] for s in old}
    previous_author = {s["source_rights"]["creator_profile"] for s in old}
    previous_flickr = {s["source_rights"]["flickr_photo_id"] for s in old}
    source = {s["photo_id"]:s for s in lines(args.assets/"sources.jsonl")}
    assert not source.keys() & previous_id
    authors, flickr, hashes = set(), set(), []
    for s in source.values():
        r = s["source_rights"]
        assert r["creator_profile"] not in authors | previous_author
        assert r["flickr_photo_id"] not in flickr | previous_flickr
        assert r["license"] == "https://creativecommons.org/licenses/by/2.0/"
        authors.add(r["creator_profile"])
        flickr.add(r["flickr_photo_id"])
        im = Image.open(args.assets/s["image"])
        x,y = s["offset"]
        w,h = s["crop_size"]
        signature = estimate_hash(im.crop((x,y,x+w,y+h)))
        assert signature == int(s["image_dhash64"],16)
        hashes.append(signature)
    min_old = min((a^b).bit_count() for a,b in product(hashes,earlier))
    min_new = min((a^b).bit_count() for a,b in combinations(hashes,2))
    assert min(min_old,min_new) >= 10

    by_source, ious = defaultdict(list), []
    for row in lines(args.assets/"masks.jsonl"):
        p = row["photo_id"]
        s = source[p]
        archive = args.zips/f"{p[0]}.zip"
        with ZipFile(archive) as z:
            raw = z.read(row["source_annotation"]["MaskPath"])
        assert digest(raw) == row["source_mask_sha256"]
        from_source = Image.open(io.BytesIO(raw)).convert("L").point(lambda n:255 if n else 0)
        from_source = from_source.resize(tuple(s["crop_size"]),Image.Resampling.NEAREST)
        padded = Image.new("L",(448,448))
        padded.paste(from_source,tuple(s["offset"]))
        mask = Image.open(args.assets/row["mask"])
        assert mask.mode == "L" and padded.tobytes() == mask.tobytes()
        reconstructed,iou = mask_answer(mask,row["answer"])
        x,y = row["anchor"]
        assert mask.getpixel((x,y)) and reconstructed[y,x]
        assert abs(iou-row["codec_iou"]) < 1e-12 and iou >= .72
        by_source[p].append((row,reconstructed,np.asarray(mask) > 0))
        ious.append(iou)
    for p in source:
        assert len(by_source[p]) == masks_per_source
        assert masks_per_source != 1 or "background" in source[p]
        for a, b in permutations(by_source[p], 2):
            x,y = a[0]["anchor"]
            assert not b[1][y,x] and not b[2][y,x]
        if point := source[p].get("background"):
            x,y = point["anchor"]
            assert all(not matrix[y-7:y+8,x-7:x+8].any() for _,r,m in by_source[p] for matrix in (r,m))
            by_source[p].append((dict(target_id=None,anchor=(x,y),answer={"status":"target_absent"}),None,None))

    frame = {r["id"]:r for r in rows(args.data/"frames.jsonl.gz")}
    archived = {}
    for h,r in frame.items():
        im = Image.open(args.frames/(h+".png"))
        assert im.mode == "RGB" and im.size == (448,448) and digest(im.tobytes()) == h
        archived[h] = np.asarray(im)
        clean = np.asarray(Image.open(args.assets/source[r["photo_id"]]["image"]))
        if r["role"] == "clean":
            assert np.array_equal(clean,archived[h])
        else:
            changed = (clean != archived[h]).any(axis=2)
            y,x = np.nonzero(changed)
            px,py = by_source[r["photo_id"]][r["option"]][0]["anchor"]
            assert (int(x.min()+x.max()),int(y.min()+y.max())) == (2*px,2*py)
            assert x.min() == px-8 and x.max() == px+8 and y.min() == py-8 and y.max() == py+8
            assert not changed[py,px]

    token_items, labels, summary = [], [], {}
    assert set(spec["views"]) == {f"{split}/gap-{gap}" for split,gap in product(splits,GAPS)}
    for split,gap in product(splits,GAPS):
        path = args.data/split/f"gap-{gap}"
        prompts = {r["id"]:r for r in rows(path/"inputs.jsonl.gz")}
        controls = {r["id"]:r for r in rows(path/"controls.jsonl.gz")}
        keys = {r["id"]:r for r in rows(path/"key.jsonl.gz")}
        assert prompts.keys() == keys.keys() == controls.keys()
        groups = Counter()
        for ident,a in prompts.items():
            k,c = keys[ident],controls[ident]
            assert set(a) == {"id","frames","question"} and set(c) == {"id","donor_id","withheld_frames","sham_frames"}
            p = k["world"]
            ordinal = ("first" if k["language"]=="en" else "першому") in a["question"]
            position = 0 if ordinal else 1
            assert k["requested_ordinal"] == position+1 and len(a["frames"]) == gap+3
            assert all(source[frame[h]["photo_id"]]["split"] == split for h in a["frames"])
            assert all(frame[h]["role"] == "clean" for h in a["frames"][2:])
            assert frame[a["frames"][-1]]["photo_id"] == p
            assert all(frame[h]["photo_id"] == p and frame[h]["role"] == "marker" for h in a["frames"][:2])
            choice = frame[a["frames"][position]]["option"]
            assert k["answer"] == by_source[p][choice][0]["answer"] and k["target_id"] == by_source[p][choice][0]["target_id"]
            donor = prompts[c["donor_id"]]
            assert donor["frames"][:2] == a["frames"][:2][::-1] and donor["frames"][2:] == a["frames"][2:]
            assert donor["question"] == a["question"] and keys[donor["id"]]["answer"] != k["answer"]
            assert controls[donor["id"]]["donor_id"] == ident and keys[donor["id"]]["pair"] == k["pair"]
            clean = a["frames"][-1]
            assert c["withheld_frames"] == [clean,clean,*a["frames"][2:]]
            assert c["sham_frames"][2:] == a["frames"][2:] and c["sham_frames"][position] == a["frames"][position]
            other = 1-position
            orig,sham = frame[a["frames"][other]],frame[c["sham_frames"][other]]
            assert orig["photo_id"] == sham["photo_id"] and orig["option"] == sham["option"]
            assert orig["role"] == "marker" and sham["role"] == "sham"
            clean_pixels = archived[clean]
            assert np.array_equal((archived[a["frames"][other]] != clean_pixels).any(axis=2),
                                  (archived[c["sham_frames"][other]] != clean_pixels).any(axis=2))
            groups[k["pair"]] += 1
            token_items.append({"prompt":json.dumps(k["answer"],sort_keys=True,separators=(",",":"))})
            labels.append((split,gap,k["language"],k["answer"]["status"]))
        assert all(size == 2 for size in groups.values())
        assert len(keys) == spec["views"][f"{split}/gap-{gap}"]["rows"]
        summary[f"{split}/gap-{gap}"] = {"rows":len(keys),"history_flip_pairs":len(groups),
                                         "final_only_pair_accuracy_ceiling":.5}
    sha = digest((args.tokenizer/"tokenizer.json").read_bytes())
    assert sha == "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
    native = subprocess.run([args.encoder,args.tokenizer],text=True,capture_output=True,check=True,
                            input="".join(json.dumps(x)+"\n" for x in token_items))
    dose = defaultdict(list)
    for (split,gap,lang,status),record in zip(labels,native.stdout.splitlines(),strict=True):
        dose[f"{split}/gap-{gap}/{lang}/{status}"].append(len(json.loads(record)))
    return dict(worlds=len(source),masks=len(ious),min_letterbox_codec_iou=min(ious),mean_letterbox_codec_iou=float(np.mean(ious)),
                min_dhash_to_prior=min_old,min_dhash_within=min_new,split_report=summary,tokenizer_sha256=sha,
                answer_tokens={k:dict(rows=len(v),sum=sum(v),max=max(v),with_one_eos=sum(v)+len(v)) for k,v in dose.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for f in ("repo","assets","data","frames","zips","tokenizer","encoder"):
        cli.add_argument(f"--{f}",type=Path,required=True)
    print(json.dumps(verify(cli.parse_args()),sort_keys=True,indent=2))
