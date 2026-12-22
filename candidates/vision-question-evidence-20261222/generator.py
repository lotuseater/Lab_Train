"""Vision question evidence v1: pictures and short videos with exact answers and exact evidence.

Original synthetic scenes (no imported media, no model output). Every row asks one question about one picture or
clip and carries, as supervision only, the answer and the evidence: the pixels and the merged-token cells (Qwen3.5
layout, 32 px cells = patch 16 x merge 2) that hold it, and for clips the frames. The evidence lets a token or
frame selector be scored by what it keeps, not only by the answer (the vision-native question probe and pruning
studies in lotuseater/probabilistic-learning-lab #1314, #1319, #1320, #1321).

Tasks:
  colour      What colour is the square? (red, green, blue, yellow)
  presence    Is there a <colour> square? yes / no. Half the rows are absent: a look-alike square of another
              colour, or no square at all (the self-confirmation case of arXiv 2612.34553).
  side        Is the square in the left or the right half?
  clip_colour A coloured square shows for 3 frames in one of 3 shots: which colour was it?
  clip_when   The same clips: did it show at the beginning, in the middle or at the end?

Media are procedural: a row stores the scene parameters, and render_image / render_clip rebuild the exact RGB bytes,
whose SHA-256 the row stores (raw row-major RGB8, not PNG, so zlib versions do not matter). Standard library only.

usage: python3 generator.py              # writes train.jsonl and manifest.json next to this file
       python3 generator.py --png DIR N  # also writes the first N rows' media as PNG files for viewing
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

SCHEMA = "vision-question-evidence-v1"
SEED = 20261222
IMAGE = 448            # picture side; 14 x 14 merged cells of 32 px (196 visual tokens)
CLIP = 224             # clip frame side; 7 x 7 cells
FRAMES = 30
CELL = 32
SQUARE = 56
EVENT_SQUARE = 90
COLOURS = {"red": (220, 30, 30), "green": (40, 180, 40), "blue": (30, 60, 220), "yellow": (230, 210, 30)}
NAMES = list(COLOURS)
GREY = (128, 128, 128)
WHEN = ["beginning", "middle", "end"]
# Wordings: 0..2 for training groups, 3 held out (rows of the "check_wording" split use it).
WORDING = {
    "colour": ["What colour is the square in this picture? Answer with one word.",
               "Which colour does the square have? Reply with one word.",
               "Name the colour of the square. One word.",
               "Tell me the square's colour in a single word."],
    "presence": ["Is there a {c} square in this picture? Answer yes or no.",
                 "Does this picture contain a {c} square? Reply yes or no.",
                 "Can you see a {c} square here? Yes or no.",
                 "Answer yes or no: is a {c} square shown?"],
    "side": ["Is the square in the left or the right half of the picture? Answer left or right.",
             "Which half holds the square, left or right? One word.",
             "Left or right: where is the square?",
             "Answer left or right: on which side is the square?"],
    "clip_colour": ["A coloured square appeared briefly in this video. What colour was it? Answer with one word.",
                    "For a moment a coloured square showed up. Which colour? One word.",
                    "What colour was the square that flashed in the video? Reply with one word.",
                    "Name the colour of the square seen for a short time. One word."],
    "clip_when": ["A coloured square appeared briefly. Was it at the beginning, in the middle or at the end of the video? Answer with one word.",
                  "When did the short-lived square show up: beginning, middle or end? One word.",
                  "Beginning, middle or end: when was the coloured square visible?",
                  "Answer beginning, middle or end: when did the coloured square appear?"],
}
COUNTS = {"colour": 1200, "presence": 1200, "side": 600, "clip": 400}


class Rng:
    """splitmix64: the same numbers on every Python version and platform."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFFFFFFFFFF

    def next(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        return z ^ (z >> 31)

    def below(self, n: int) -> int:
        return self.next() % n

    def between(self, lo: int, hi: int) -> int:  # inclusive
        return lo + self.below(hi - lo + 1)


# --- rendering -----------------------------------------------------------------------------------------------

def background(side: int, control: list[list[list[int]]], base: tuple[int, int, int]) -> bytearray:
    """Bilinear interpolation of a 5 x 5 RGB control grid over side x side pixels, plus a base colour."""
    n = len(control)
    pos = [(i * (n - 1)) / (side - 1) for i in range(side)]
    lo = [min(int(p), n - 2) for p in pos]
    fr = [p - l for p, l in zip(pos, lo)]
    out = bytearray(side * side * 3)
    for y in range(side):
        y0, fy = lo[y], fr[y]
        row = [[(1 - fy) * control[y0][x][c] + fy * control[y0 + 1][x][c] for c in range(3)] for x in range(n)]
        o = y * side * 3
        for x in range(side):
            x0, fx = lo[x], fr[x]
            a, b = row[x0], row[x0 + 1]
            for c in range(3):
                v = int((1 - fx) * a[c] + fx * b[c] + 0.5) + base[c]
                out[o] = 255 if v > 255 else v
                o += 1
    return out


def rect(img: bytearray, side: int, x: int, y: int, w: int, h: int, rgb: tuple[int, int, int]) -> None:
    line = bytes(rgb) * w
    for yy in range(max(0, y), min(side, y + h)):
        o = (yy * side + max(0, x)) * 3
        img[o:o + len(line)] = line[: 3 * (min(side, x + w) - max(0, x))]


def disc(img: bytearray, side: int, cx: int, cy: int, r: int, rgb: tuple[int, int, int]) -> None:
    for yy in range(max(0, cy - r), min(side, cy + r + 1)):
        dy = yy - cy
        half = int((r * r - dy * dy) ** 0.5)
        x0, x1 = max(0, cx - half), min(side - 1, cx + half)
        o = (yy * side + x0) * 3
        img[o:o + 3 * (x1 - x0 + 1)] = bytes(rgb) * (x1 - x0 + 1)


def render_image(scene: dict) -> bytes:
    img = background(IMAGE, scene["control"], tuple(scene["base"]))
    for cx, cy in scene["discs"]:
        disc(img, IMAGE, cx, cy, 18, GREY)
    if scene["square"] is not None:
        x, y = scene["square"]
        rect(img, IMAGE, x, y, SQUARE, SQUARE, COLOURS[scene["square_colour"]])
    return bytes(img)


def render_clip(scene: dict) -> list[bytes]:
    backs = [background(CLIP, c, tuple(b)) for c, b in zip(scene["controls"], scene["bases"])]
    bounds = scene["shot_bounds"]
    frames = []
    for f in range(FRAMES):
        s = 0 if f < bounds[0] else 1 if f < bounds[1] else 2
        img = bytearray(backs[s])
        rect(img, CLIP, (10 + 3 * f) % 180, 150, 20, 20, GREY)
        if scene["event_frame"] <= f < scene["event_frame"] + 3:
            x, y = scene["event_square"]
            rect(img, CLIP, x, y, EVENT_SQUARE, EVENT_SQUARE, COLOURS[scene["colour"]])
        frames.append(bytes(img))
    return frames


def cells(side: int, x: int, y: int, w: int, h: int) -> list[int]:
    g = side // CELL
    return [cy * g + cx for cy in range(g) for cx in range(g)
            if cx * CELL < x + w and x < (cx + 1) * CELL and cy * CELL < y + h and y < (cy + 1) * CELL]


def png(path: Path, side: int, rgb: bytes) -> None:
    raw = b"".join(b"\x00" + rgb[y * side * 3:(y + 1) * side * 3] for y in range(side))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# --- scenes and rows ---------------------------------------------------------------------------------------

def control_grid(rng: Rng) -> list[list[list[int]]]:
    return [[[rng.below(90) for _ in range(3)] for _ in range(5)] for _ in range(5)]


def image_scene(rng: Rng, square_colour: str | None) -> dict:
    hue = rng.below(81)
    scene = {"kind": "image", "side": IMAGE, "control": control_grid(rng), "base": [120, 100, 80 + hue],
             "discs": [[rng.between(28, IMAGE - SQUARE - 8 + 20), rng.between(28, IMAGE - SQUARE - 8 + 20)] for _ in range(4)],
             "square": None, "square_colour": square_colour}
    if square_colour is not None:
        scene["square"] = [rng.between(8, IMAGE - SQUARE - 8), rng.between(8, IMAGE - SQUARE - 8)]
    return scene


def clip_scene(rng: Rng) -> dict:
    bounds = [FRAMES // 3, 2 * FRAMES // 3]
    shot = rng.below(3)
    s0 = 0 if shot == 0 else bounds[shot - 1]
    s1 = FRAMES if shot == 2 else bounds[shot]
    return {"kind": "clip", "side": CLIP, "frames": FRAMES, "shot_bounds": bounds,
            "controls": [control_grid(rng) for _ in range(3)], "bases": [[140 - 40 * s, 90, 60 + 50 * s] for s in range(3)],
            "colour": NAMES[rng.below(4)], "event_shot": shot,
            "event_frame": rng.between(s0 + 1, max(s0 + 1, s1 - 4)),
            "event_square": [rng.below(121), rng.below(121)]}


def split_of(group: int) -> tuple[str, int]:
    """10% of groups are checks: half on a training wording, half on the held-out wording 3."""
    h = int(hashlib.sha256(f"{SCHEMA}:{group}".encode()).hexdigest()[:8], 16)
    if h % 20 == 0:
        return "check", h // 20 % 3
    if h % 20 == 1:
        return "check_wording", 3
    return "train", h // 20 % 3


def build() -> list[dict]:
    rng = Rng(SEED)
    rows: list[dict] = []
    group = 0

    def add(task: str, scene: dict, question: str, answer: str, evidence: dict, media: str, grp: int, wording: int,
            split: str, audit: dict) -> None:
        rows.append({"id": f"vqe-{len(rows):05d}", "group": f"g{grp:05d}", "split": split, "task": task,
                     "input": {"question": question, "media": scene, "media_sha256": media},
                     "target": {"answer": answer}, "evidence": evidence, "audit": dict(audit, wording=wording)})

    for task in ("colour", "presence", "side"):
        for i in range(COUNTS[task]):
            split, wording = split_of(group)
            if task == "presence":
                asked = NAMES[i % 4]
                kind = ["present", "present", "other_colour", "no_square"][(i // 4) % 4]
                shown = asked if kind == "present" else None if kind == "no_square" else NAMES[(NAMES.index(asked) + 1 + rng.below(3)) % 4]
                scene = image_scene(rng, shown)
                question = WORDING[task][wording].format(c=asked)
                answer = "yes" if kind == "present" else "no"
                audit = {"asked": asked, "absent_kind": None if kind == "present" else kind}
            else:
                scene = image_scene(rng, NAMES[rng.below(4)])
                question = WORDING[task][wording]
                x = scene["square"][0]
                answer = scene["square_colour"] if task == "colour" else ("left" if x + SQUARE / 2 < IMAGE / 2 else "right")
                audit = {}
            evidence = {"cell_px": CELL, "grid": IMAGE // CELL, "square_xywh": None, "cells": []}
            if scene["square"] is not None:
                x, y = scene["square"]
                evidence["square_xywh"] = [x, y, SQUARE, SQUARE]
                evidence["cells"] = cells(IMAGE, x, y, SQUARE, SQUARE)
            add(task, scene, question, answer, evidence, hashlib.sha256(render_image(scene)).hexdigest(),
                group, wording, split, audit)
            group += 1

    for _ in range(COUNTS["clip"]):
        split, wording = split_of(group)
        scene = clip_scene(rng)
        digest = hashlib.sha256(b"".join(render_clip(scene))).hexdigest()
        x, y = scene["event_square"]
        evidence = {"cell_px": CELL, "grid": CLIP // CELL, "frames": list(range(scene["event_frame"], scene["event_frame"] + 3)),
                    "square_xywh": [x, y, EVENT_SQUARE, EVENT_SQUARE], "cells": cells(CLIP, x, y, EVENT_SQUARE, EVENT_SQUARE)}
        add("clip_colour", scene, WORDING["clip_colour"][wording], scene["colour"], evidence, digest, group, wording, split, {})
        add("clip_when", scene, WORDING["clip_when"][wording], WHEN[scene["event_shot"]], evidence, digest, group, wording, split, {})
        group += 1
    return rows


def main(argv: list[str]) -> int:
    here = Path(__file__).resolve().parent
    rows = build()
    data = "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in rows).encode()
    (here / "train.jsonl").write_bytes(data)
    tasks: dict[str, int] = {}
    splits: dict[str, int] = {}
    for r in rows:
        tasks[r["task"]] = tasks.get(r["task"], 0) + 1
        splits[r["split"]] = splits.get(r["split"], 0) + 1
    manifest = {
        "schema": SCHEMA,
        "status": "candidate_train_and_public_checks",
        "source": "Original deterministic procedural pictures and clips; no imported assets or model outputs.",
        "generator_sha256": hashlib.sha256((here / "generator.py").read_bytes()).hexdigest(),
        "files": {"train.jsonl": hashlib.sha256(data).hexdigest()},
        "rows": len(rows),
        "groups": len({r["group"] for r in rows}),
        "tasks": dict(sorted(tasks.items())),
        "splits": dict(sorted(splits.items())),
        "media": {"image_side": IMAGE, "clip_side": CLIP, "clip_frames": FRAMES, "cell_px": CELL,
                  "digest": "sha256 of raw row-major RGB8 bytes (clips: all frames in order)"},
        "input_rule": "Only input.question and the rendered media belong in the model input; target, evidence and audit are supervision/provenance.",
        "rights": "No imported assets. No separate redistribution license granted. External overlap unreviewed.",
        "blind_use": False,
    }
    (here / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    if len(argv) >= 3 and argv[0] == "--png":
        out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True)
        for r in rows[: int(argv[2])]:
            m = r["input"]["media"]
            if m["kind"] == "image":
                png(out / f"{r['id']}.png", IMAGE, render_image(m))
            else:
                for f, frame in enumerate(render_clip(m)):
                    png(out / f"{r['id']}-f{f:02d}.png", CLIP, frame)
    print(json.dumps({"rows": len(rows), "tasks": tasks, "splits": splits}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
