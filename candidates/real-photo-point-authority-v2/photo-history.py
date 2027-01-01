"""Materialize a train-only photo history diagnostic from Lab_Train #467."""
import argparse
import hashlib
import io
import itertools
import json
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parent / "data"
PIN = "1062f60809fa0e5e9c9bb1264599cde3f5e747bc00638c91e336f497e6d51b25"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def main(out, gap):
    require(0 <= gap <= 64, "gap must be 0..64")
    raw = (ROOT / "MANIFEST.json").read_bytes()
    require(digest(raw) == PIN, "unexpected point corpus")
    files = json.loads(raw)["files"]

    def read(key):
        require(key.startswith("train/") and key in files, key)
        data = (ROOT / key).read_bytes()
        require(digest(data) == files[key], key)
        return data

    def rows(name):
        return [json.loads(line) for line in read("train/" + name + ".jsonl").splitlines()]

    prompts = {x["id"]: x for x in rows("inputs")}
    targets = rows("targets")
    masks = {r["target_id"]: r for r in rows("masks")}
    require(len(prompts) == len(targets) == len({t["id"] for t in targets}) == 162, "row drift")
    out.mkdir(parents=True, exist_ok=False)
    frames = out / "frames"
    frames.mkdir()

    def save(image):
        # All model inputs use exactly the same RGB letterbox and lossless encoding.
        image = ImageOps.pad(image, (448, 448), method=Image.Resampling.BICUBIC, color=(127, 127, 127))
        key = digest(image.tobytes())
        image.save(frames / (key + ".png"))
        return key

    clean = {}
    cues = {}
    groups = {}
    for t in targets:
        row = prompts[t["id"]]
        photo = t["photo_id"]
        groups.setdefault((photo, t["language"]), []).append(t)
        answer = t["answer"]
        if answer["status"] == "outlined":
            require(sum(answer["runs"]) == 48**2, "wrong mask grid")
            require(masks[t["target_id"]]["point"] == row["anchor"], "wrong instance")
        else:
            require(t["target_id"] is None and answer == {"status": "target_absent"}, "invalid absence")
        require(row["image"] == "train/images/" + photo + ".png", "wrong source")
        image = Image.open(io.BytesIO(read(row["image"]))).convert("RGB")
        if photo not in clean:
            clean[photo] = save(image)
        x, y = (round(v * (n - 1) / 1000) for v, n in zip(row["anchor"], image.size))
        # The point is supplied by the task. Never draw a target shape or category.
        draw = ImageDraw.Draw(image)
        for r, color in [(8, "black"), (6, "white"), (4, "magenta")]:
            draw.ellipse((x-r, y-r, x+r, y+r), outline=color, width=2)
        cues[t["id"]] = save(image)
        require(cues[t["id"]] != clean[photo], "invisible mark")
    photos = sorted(clean)
    require(len(photos) == len(set(clean.values())) == 33 and len(groups) == 66, "source drift")
    cases = []
    pairs = 0
    for (photo, lang), group in sorted(groups.items()):
        i = photos.index(photo)
        distractors = [clean[photos[(i + 1 + k % (len(photos)-1)) % len(photos)]] for k in range(gap)]
        for a, b in itertools.combinations(group, 2):
            require(cues[a["id"]] != cues[b["id"]] and a["answer"] != b["answer"], "indistinguishable")
            for which in [0, 1]:
                if lang == "en":
                    ordinal = ["first", "second"][which]
                    q = f"Outline on the final photo the object marked in the {ordinal} marked photo. Return 48x48 row-major alternating runs starting with background as JSON with status outlined and runs, or status target_absent for a background point."
                else:
                    ordinal = ["першому", "другому"][which]
                    q = f"На останньому фото обведіть об’єкт, позначений на {ordinal} фото з міткою. Поверніть JSON зі статусом outlined і runs для маски 48×48 по рядках, починаючи з тла, або статусом target_absent для точки на тлі."
                for order in [(a,b), (b,a)]:
                    chosen = order[which]
                    visible = {"frames": [cues[t["id"]] for t in order] + distractors + [clean[photo]], "question": q}
                    label = {"pair": pairs, "source": photo, "language": lang,
                             "target_row": chosen["id"], "answer": chosen["answer"]}
                    cases.append((visible, label))
                pairs += 1
    random.Random(13744).shuffle(cases)
    for side, name in enumerate(["inputs", "targets"]):
        with (out / (name + ".jsonl")).open("x", encoding="utf-8") as stream:
            for case in cases:
                print(json.dumps(case[side], ensure_ascii=False, sort_keys=True), file=stream)
    # Check the actual written rows and decoded pixels, including cueless suffix equality.
    for key in set(clean.values()) | set(cues.values()):
        with Image.open(frames / (key + ".png")) as im:
            require(im.size == (448, 448) and im.mode == "RGB" and digest(im.tobytes()) == key, "bad frame")
    matched = {}
    with (out / "inputs.jsonl").open(encoding="utf-8") as xs, (out / "targets.jsonl").open(encoding="utf-8") as ys:
        for x, y in zip(xs, ys, strict=True):
            x, y = json.loads(x), json.loads(y)
            matched.setdefault(y["pair"], []).append((x, y))
    for (x, y), (u, v) in matched.values():
        require(x["question"] == u["question"] and x["frames"][2:] == u["frames"][2:], "suffix mismatch")
        require(x["frames"][:2] == u["frames"][:2][::-1] and y["answer"] != v["answer"], "order control")
    require(len(matched) == pairs == 252, "pair count")
    print(json.dumps({"train_sources": len(photos), "gap": gap, "pairs": pairs,
                      "rows": len(cases), "frames": len(list(frames.glob("*.png"))),
                      "absent_rows": sum(y["answer"]["status"] == "target_absent" for _,y in cases)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--gap", type=int, default=8)
    args = parser.parse_args()
    main(args.out, args.gap)
