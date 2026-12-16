"""Create or verify an original, training-only RGB timing candidate."""
import argparse
from base64 import b64encode, b64decode
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "train.jsonl"
META = ROOT / "manifest.json"
SIZE = 24
LENGTH = 24
N = 128
INDICES = tuple(129 if i == 57 else i for i in range(N))
Y, X = np.indices((SIZE, SIZE))


def digest(raw):
    return sha256(raw).hexdigest()


def encode(mask):
    return b64encode(np.packbits(mask, bitorder="big")).decode("ascii")


def decode(bits):
    raw = b64decode(bits, validate=True)
    if len(raw) != SIZE * SIZE // 8:
        raise ValueError("bad mask size")
    return np.unpackbits(np.frombuffer(raw, np.uint8)).reshape(SIZE, SIZE)


def bank(row):
    masks = [np.zeros_like(X)] + [decode(b) for b in row["masks"]]
    return np.asarray(row["palette"], dtype=np.uint8)[np.stack(masks)]


def examples(row):
    """Yield only contiguous RGB frames and a separate numeric timing target."""
    images = bank(row)
    for clip in row["clips"]:
        yield images[clip["order"]], tuple(clip["target"])


def timing(active):
    runs = np.flatnonzero(np.diff(np.r_[False, active, False]))
    if len(runs) != 4:
        return None
    a, b, c, d = map(int, runs)
    return b-a, c-b, d-c


def scene(index):
    rng = np.random.default_rng(61300200 + index)
    tiny, clipped = index % 2, (index // 2) % 2
    radius = rng.uniform(2.6, 3.6) if tiny else rng.uniform(4.3, 6.4)
    x, y = X-rng.uniform(8, 15), Y-rng.uniform(8, 15)
    angle = rng.uniform(0, np.pi/2)
    u = abs(x*np.cos(angle) + y*np.sin(angle))
    v = abs(y*np.cos(angle) - x*np.sin(angle))
    visible = x <= (.55 * radius if clipped else SIZE)
    disk = visible & (x*x + y*y <= radius**2)
    # Sublevel sets are plus signs. Match the visible disk's pixel count exactly.
    distance = np.maximum(np.maximum(u, v), np.minimum(u, v)/.49)
    rank = np.argsort(np.where(visible, distance, np.inf), axis=None, kind="stable")
    plus = np.zeros_like(disk)
    plus.flat[rank[:disk.sum()]] = True
    if np.array_equal(disk, plus):
        raise ValueError("unidentifiable training pair")
    masks = sorted([encode(disk), encode(plus)], key=lambda s: digest(s.encode()))
    target = 1 + masks.index(encode(disk))
    bg = int(rng.integers(12, 118))
    fg = [215, 52, 31] if rng.integers(2) else [38, 76, 233]
    # Both symbols occupy a+b ticks. The gaps for A and B differ by g3-g1.
    a, b = sorted(map(int, rng.choice([1, 2, 3, 4], 2, replace=False)))
    g1, g3 = map(int, rng.choice([1, 2, 3], 2, replace=False))
    g2 = int(rng.integers(1, 4))
    span = 2*(a+b) + g1+g2+g3
    start = int(rng.integers(0, LENGTH-span+1))
    clips = []
    for p, q in [(1, 2), (2, 1)]:
        order = ([0]*start + [p]*a + [0]*g1 + [q]*b + [0]*g2 +
                 [p]*b + [0]*g3 + [q]*a + [0]*(LENGTH-span-start))
        clips.append(dict(order=order, target=timing(np.array(order) == target)))
    rng.shuffle(clips)
    return dict(group=f"vrt1-{index:03}", tiny=tiny, clipped=clipped,
                palette=[[bg]*3, fg], masks=masks, disk_index=target, clips=clips)


def build():
    raw = b"".join((json.dumps(scene(i), separators=(",", ":"))+"\n").encode()
                   for i in INDICES)
    manifest = dict(schema="visual-run-timing-v1", status="candidate_train_only",
                    source="original synthetic pixels and targets, pixels.py:scene",
                    generator_sha256=digest(Path(__file__).read_bytes()),
                    seed_rule="61300200 + group suffix, 0..127 with 57 replaced by 129",
                    excluded={"57": "disk and plus identical after rasterization"},
                    rights="No imported assets. Redistribution license unspecified.",
                    groups=N, clips=2*N, frames_per_clip=LENGTH, side=SIZE,
                    path=DATA.name, sha256=digest(raw), bytes=len(raw),
                    prompt_en="Count the frames in the first disk run, the intervening gap and the second disk run. Ignore plus signs.",
                    prompt_uk="Полічи кадри в першій появі диска, у проміжку між появами та в другій появі. Ігноруй знаки плюс.")
    return raw, (json.dumps(manifest, indent=2, ensure_ascii=False)+"\n").encode()


def load():
    raw, meta = build()
    if DATA.read_bytes() != raw or META.read_bytes() != meta:
        raise ValueError("candidate differs from deterministic rebuild")
    return [json.loads(line) for line in raw.splitlines()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="create new files only")
    if parser.parse_args().write:
        if DATA.exists() or META.exists():
            raise FileExistsError("refusing to replace candidate")
        raw, meta = build()
        DATA.write_bytes(raw)
        META.write_bytes(meta)
    print(len(load()), digest(DATA.read_bytes()))
