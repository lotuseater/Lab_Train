"""Derive train-only same-class foreign-instance contrasts from Lab_Train #504."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import product
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "independent-photo-history-v1"))
from build_sequences import GAPS, ORDINALS, digest, read, save_rows

COMMIT = "75e33c7c40e66a0088e70626d5f9c3f8830a69c0"
PROMPTS = {
    "en": "Look at the ring in the {ordinal} marked photo. Outline that exact object in the final photo. An object of the same kind is not a substitute. If the exact object is missing, return JSON with status target_absent. Otherwise return status outlined with 48×48 row-major runs alternating background and object, beginning with background.",
    "uk": "Подивіться на кільце на {ordinal} позначеному фото. Обведіть на фінальному фото саме той об’єкт. Інший об’єкт того самого виду не підходить. Якщо позначеного об’єкта немає, поверніть JSON зі статусом target_absent. Інакше поверніть статус outlined і runs для маски 48×48 по рядках, чергуючи тло й об’єкт і починаючи з тла.",
}


def load_rows(path):
    return [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]


def build(parent, output):
    assets = parent / "assets"
    source_manifest = (assets / "MANIFEST.json").read_bytes()
    manifest = json.loads(source_manifest)
    for name, checksum in manifest["files"].items():
        if digest((assets / name).read_bytes()) != checksum:
            raise ValueError(f"source asset mismatch: {name}")
    frame_bytes = (parent / "data/frames.jsonl.gz").read_bytes()
    frame_manifest = json.loads((parent / "data/MANIFEST.json").read_bytes())
    if frame_manifest["asset_manifest_sha256"] != digest(source_manifest):
        raise ValueError("source and frame manifests disagree")
    if frame_manifest["files"]["frames.jsonl.gz"]["sha256"] != digest(frame_bytes):
        raise ValueError("source frame index mismatch")
    photographs = read(assets / "sources.jsonl")
    if any(row["split"] != "train" for row in photographs):
        raise ValueError("all source photographs must be train")
    targets = defaultdict(list)
    for target in read(assets / "masks.jsonl"):
        targets[target["photo_id"]].append(target)
    frame_rows = load_rows(parent / "data/frames.jsonl.gz")
    frames = {(r["photo_id"], r["role"], r["option"]): r["id"] for r in frame_rows}
    clean = {row["photo_id"]: frames[row["photo_id"], "clean", None] for row in photographs}
    pair_bytes = Path(__file__).with_name("pairs.json").read_bytes()
    pairs = json.loads(pair_bytes)
    files, views = {}, {}
    for gap in GAPS:
        inputs, keys, controls = [], [], []
        for review in pairs:
            pair = tuple(review["photos"])
            a, b = pair
            label = review["annotation_label"]
            for p in pair:
                if len(targets[p]) != 2 or any(t["source_annotation"]["LabelName"] != label for t in targets[p]):
                    raise ValueError(f"reviewed annotation changed: {p}")
            distractors = sorted(
                clean.keys() - set(pair),
                key=lambda photo: digest(f"distractor/{a}/{b}/{photo}".encode()),
            )[:gap]
            if len(distractors) != gap:
                raise ValueError(f"not enough distinct distractors for gap {gap}")
            for option, language, ordinal in product(range(2), PROMPTS, range(2)):
                question = PROMPTS[language].format(ordinal=ORDINALS[language][ordinal])
                group = f"{a}/{b}/{gap}/{option}/{language}/{ordinal}"
                ids = [[f"pi-{digest(f'{group}/{order}/{final}'.encode())[:24]}"
                        for final in range(2)] for order in range(2)]
                for order, final in product(range(2), repeat=2):
                    cue = pair if order == 0 else pair[::-1]
                    chosen = cue[ordinal]
                    last = pair[final]
                    ident = ids[order][final]
                    suffix = [*(clean[p] for p in distractors), clean[last]]
                    target = targets[last][option] if chosen == last else None
                    inputs.append(dict(id=ident, question=question,
                                       frames=[frames[p, "marker", option] for p in cue] + suffix))
                    keys.append(dict(id=ident, source_cluster=f"{a}/{b}", group=group,
                                     label=label, language=language, ordinal=ordinal + 1,
                                     target_id=target["target_id"] if target else None,
                                     answer=target["answer"] if target else {"status": "target_absent"}))
                    controls.append(dict(id=ident, donor_id=ids[1-order][final],
                                         final_swap_id=ids[order][1-final],
                                         withheld_frames=[*(clean[p] for p in cue), *suffix],
                                         sham_frames=[*(frames[p, "marker" if j == ordinal else "sham", option]
                                                        for j, p in enumerate(cue)), *suffix]))
        for name, rows in (("inputs", inputs), ("key", keys), ("controls", controls)):
            path = f"train/gap-{gap}/{name}.jsonl.gz"
            files[path] = save_rows(output / path, rows)
        views[str(gap)] = dict(rows=len(inputs), quartets=len(inputs) // 4,
                               source_clusters=len(pairs), worlds=len(pairs) * 2)
    report = dict(id="photo-history-instance-absence-v1", split="train", source_commit=COMMIT,
                  source_asset_manifest_sha256=digest(source_manifest),
                  source_frame_index_sha256=digest(frame_bytes), reviewed_pairs_sha256=digest(pair_bytes),
                  frame_index="Reuse #504 data/frames.jsonl.gz and materialized frames",
                  files=files, views=views)
    (output / "MANIFEST.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--parent", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    build(args.parent, args.out)
