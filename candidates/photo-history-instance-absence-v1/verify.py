"""Check identity contrasts from frame pixels and independently inspect source masks."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

COMMIT = "75e33c7c40e66a0088e70626d5f9c3f8830a69c0"
PINNED = "candidates/independent-photo-history-v2"
TOKENIZER = "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"


def sha(raw):
    return sha256(raw).hexdigest()


def rows(raw):
    return [json.loads(line) for line in gzip.decompress(raw).splitlines()]


def restore(answer):
    values = np.repeat(np.arange(len(answer["runs"])) % 2, answer["runs"])
    assert values.size == 48 * 48
    return np.asarray(Image.fromarray(values.reshape(48, 48).astype(np.uint8)).resize(
        (448, 448), Image.Resampling.NEAREST
    ), dtype=bool)


def verify(args):
    spec = json.loads((args.data / "MANIFEST.json").read_bytes())
    assert spec["split"] == "train" and spec["source_commit"] == COMMIT
    assert set(spec["views"]) == {"0", "8", "64"}
    expected_tables = ("assets/MANIFEST.json", "assets/masks.jsonl", "assets/sources.jsonl",
                       "data/frames.jsonl.gz", "data/MANIFEST.json")
    for name in expected_tables:
        blob = subprocess.check_output(["git", "-C", args.repo, "show", f"{COMMIT}:{PINNED}/{name}"])
        assert blob == (args.parent / name).read_bytes(), name
    pair_bytes = Path(__file__).with_name("pairs.json").read_bytes()
    assert sha(pair_bytes) == spec["reviewed_pairs_sha256"]
    reviews = {tuple(sorted(r["photos"])): r for r in json.loads(pair_bytes)}
    assert len({photo for pair in reviews for photo in pair}) == 2 * len(reviews)
    asset_manifest = (args.parent / "assets/MANIFEST.json").read_bytes()
    for name, checksum in json.loads(asset_manifest)["files"].items():
        assert sha((args.parent / "assets" / name).read_bytes()) == checksum, name
    assert sha(asset_manifest) == spec["source_asset_manifest_sha256"]
    raw_frames = (args.parent / "data/frames.jsonl.gz").read_bytes()
    assert sha(raw_frames) == spec["source_frame_index_sha256"]
    source = {s["photo_id"]: s for s in map(json.loads, (args.parent / "assets/sources.jsonl").read_text().splitlines())}
    assert all(row["split"] == "train" for row in source.values())
    masks = defaultdict(list)
    for target in map(json.loads, (args.parent / "assets/masks.jsonl").read_text().splitlines()):
        masks[target["photo_id"]].append(target)
    frame = {r["id"]: r for r in rows(raw_frames)}
    clean = {info["photo_id"]: ident for ident, info in frame.items() if info["role"] == "clean"}
    archive = {}
    for ident in frame:
        with Image.open(args.frames / (ident + ".png")) as image:
            decoded = image.convert("RGB")
            assert decoded.size == (448, 448) and sha(decoded.tobytes()) == ident
            archive[ident] = np.asarray(decoded)
    for p, ident in clean.items():
        with Image.open(args.parent / "assets" / source[p]["image"]) as image:
            assert np.array_equal(archive[ident], np.asarray(image.convert("RGB")))
    observed = {}
    for ident, meta in frame.items():
        p, role, index = (meta[k] for k in ("photo_id", "role", "option"))
        if role == "clean" or index >= len(masks[p]):
            continue
        delta = (archive[ident] != archive[clean[p]]).any(axis=2)
        y, x = np.where(delta)
        cx, cy = int((x.min() + x.max()) / 2), int((y.min() + y.max()) / 2)
        hit = []
        for target in masks[p]:
            with Image.open(args.parent / "assets" / target["mask"]) as image:
                full = np.asarray(image) > 0
            mask = restore(target["answer"])
            assert np.logical_and(mask, full).sum() / np.logical_or(mask, full).sum() >= .72
            if full[cy, cx] and mask[cy, cx]:
                hit.append(target)
        assert len(hit) == 1 and [cx, cy] == hit[0]["anchor"]
        observed[ident] = hit[0]
    tables = {}
    assert set(spec["files"]) == {
        f"train/gap-{gap}/{kind}.jsonl.gz"
        for gap in (0, 8, 64) for kind in ("inputs", "key", "controls")
    }
    for name, proof in spec["files"].items():
        blob = (args.data / name).read_bytes()
        table = rows(blob)
        assert sha(blob) == proof["sha256"] and len(table) == proof["rows"]
        tables[name] = {r["id"]: r for r in table}
        assert len(tables[name]) == len(table)
    qualified, token_ids = {}, []
    for gap in (0, 8, 64):
        prefix = f"train/gap-{gap}"
        inputs, keys, interventions = (tables[f"{prefix}/{kind}.jsonl.gz"] for kind in ("inputs", "key", "controls"))
        assert inputs.keys() == keys.keys() == interventions.keys()
        groups, memberships = defaultdict(list), {}
        counts = Counter()
        for ident, row in inputs.items():
            assert set(row) == {"id", "question", "frames"}
            gold, control = keys[ident], interventions[ident]
            language = gold["language"]
            first, second = ("first", "second") if language == "en" else ("першому", "другому")
            question_words = row["question"].split()
            assert (first in question_words) != (second in question_words)
            ordinal = 0 if first in question_words else 1
            assert ordinal + 1 == gold["ordinal"]
            sequence = row["frames"]
            assert len(sequence) == gap + 3
            left, right = (observed[h] for h in sequence[:2])
            a, b = left["photo_id"], right["photo_id"]
            assert a != b and all(frame[h]["role"] == "marker" for h in sequence[:2])
            assert left["source_annotation"]["LabelName"] == right["source_annotation"]["LabelName"] == gold["label"]
            assert all(frame[h]["role"] == "clean" for h in sequence[2:])
            middle = {frame[h]["photo_id"] for h in sequence[2:-1]}
            assert len(middle) == gap and not middle.intersection({a, b})
            last = frame[sequence[-1]]["photo_id"]
            assert last in (a, b)
            hit = observed[sequence[ordinal]]
            present = last == hit["photo_id"]
            assert gold["target_id"] == (hit["target_id"] if present else None)
            assert gold["answer"] == (hit["answer"] if present else {"status": "target_absent"})
            assert control["withheld_frames"] == [clean[a], clean[b], *sequence[2:]]
            swapped = inputs[control["donor_id"]]
            alternate = inputs[control["final_swap_id"]]
            assert swapped["frames"] == sequence[1::-1] + sequence[2:]
            assert alternate["frames"] == sequence[:-1] + [clean[b if last == a else a]]
            for companion, relation in ((swapped, "donor_id"), (alternate, "final_swap_id")):
                assert companion["question"] == row["question"]
                assert keys[companion["id"]]["group"] == gold["group"]
                assert interventions[companion["id"]][relation] == ident
            sham = control["sham_frames"]
            assert sham[2:] == sequence[2:] and sham[ordinal] == sequence[ordinal]
            old, new = sequence[1-ordinal], sham[1-ordinal]
            assert old != new and frame[new]["role"] == "sham" and observed[old] == observed[new]
            unmarked = archive[clean[observed[old]["photo_id"]]]
            assert np.array_equal((archive[old] != unmarked).any(axis=2), (archive[new] != unmarked).any(axis=2))
            pair = tuple(sorted((a, b)))
            assert reviews[pair]["annotation_label"] == gold["label"]
            for photo in pair:
                assert memberships.setdefault(photo, pair) == pair
            groups[gold["group"]].append((a, last, present, row["question"]))
            counts[f"{language}/{gold['answer']['status']}"] += 1
            token_ids.append((gap, language, gold["answer"]))
        for quartet in groups.values():
            assert len(quartet) == 4
            assert len({(a, last) for a, last, _, _ in quartet}) == 4
            assert len({question for _, _, _, question in quartet}) == 1
            assert sum(present for _, _, present, _ in quartet) == 2
            for field in (0, 1):
                for value in {row[field] for row in quartet}:
                    assert {row[2] for row in quartet if row[field] == value} == {True, False}
        assert set(memberships.values()) == reviews.keys()
        assert spec["views"][str(gap)] == dict(rows=len(inputs), quartets=len(groups),
                                               source_clusters=len(set(memberships.values())), worlds=len(memberships))
        qualified[str(gap)] = dict(counts=counts, gap_photos=gap, final_only_row_ceiling=.5,
                                   cue_only_row_ceiling=.5, final_or_cue_only_complete_ceiling=0)
    assert sha((args.tokenizer / "tokenizer.json").read_bytes()) == TOKENIZER
    payload = "".join(json.dumps({"prompt": json.dumps(a, sort_keys=True, separators=(",", ":"))}) + "\n"
                      for _, _, a in token_ids)
    native = subprocess.run([args.encoder, args.tokenizer], text=True, input=payload, capture_output=True, check=True)
    dose = Counter()
    for (gap, language, answer), encoded in zip(token_ids, native.stdout.splitlines(), strict=True):
        dose[f"gap-{gap}/{language}/{answer['status']}"] += len(json.loads(encoded))
    return dict(views=qualified, answer_tokens=dose, tokenizer_sha256=TOKENIZER,
                source_commit=COMMIT, source_worlds_novel=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("repo", "parent", "data", "frames", "tokenizer", "encoder"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    print(json.dumps(verify(cli.parse_args()), indent=2, sort_keys=True))
