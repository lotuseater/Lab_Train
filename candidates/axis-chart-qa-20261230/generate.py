#!/usr/bin/env python3
"""Generate and independently read synthetic chart calibration counterfactuals."""

import argparse
import hashlib
import json
import random
import struct
import zipfile
import zlib
from pathlib import Path

SIDE = 224
GLYPHS = ("111101101101111", "010110010010111", "111001111100111",
          "111001111001111", "101101111001001", "111100111001111",
          "111100111101111", "111001010010010", "111101111101111",
          "111101111001111")
INK = (22, 32, 43)
BLUE = (18, 82, 174)
WHITE = bytes((255, 255, 255))
PROMPTS = {
    "axis": ("What value does the blue mark indicate on the axis? If the scale is missing, answer unknown.",
             "Яке значення синя позначка показує за шкалою осі? Якщо шкали немає, напишіть «невідомо»."),
    "print": ("What number is printed to the right of the blue mark?",
              "Яке число надруковане праворуч від синьої позначки?"),
}
SPLITS = {"train": (120, 117300, 0), "dev": (24, 50211, 1), "held": (24, 94631, 2)}


def line(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def png(rgb):
    stride = SIDE * 3
    scan = b"".join(b"\0" + rgb[y:y+stride] for y in range(0, len(rgb), stride))
    head = struct.pack(">IIBBBBB", SIDE, SIDE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) +
            chunk(b"IDAT", zlib.compress(scan, 9)) + chunk(b"IEND", b""))


def unpack(image):
    if image[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("PNG signature")
    at, parts = 8, []
    while at < len(image):
        size, tag = struct.unpack_from(">I4s", image, at)
        begin, end = at + 8, at + 8 + size
        data = image[begin:end]
        if struct.unpack_from(">I", image, end)[0] != zlib.crc32(tag + data):
            raise ValueError("PNG CRC")
        if tag == b"IDAT":
            parts.append(data)
        at = end + 4
    raw = zlib.decompress(b"".join(parts))
    stride = SIDE * 3 + 1
    assert len(raw) == SIDE * stride and all(raw[pos] == 0 for pos in range(0, len(raw), stride))
    return b"".join(raw[pos+1:pos+stride] for pos in range(0, len(raw), stride))


def render(layout, origin, step, level, label, visible=True):
    axis, bottom, pitch, sx, sy, style = layout
    canvas = bytearray(WHITE * SIDE * SIDE)

    def rect(x, y, w, h, color):
        assert 0 <= x <= SIDE-w and 0 <= y <= SIDE-h
        for j in range(y, y+h):
            i = (j * SIDE + x) * 3
            canvas[i:i+3*w] = bytes(color) * w

    def digits(number, x, y):
        for i, c in enumerate(str(number)):
            for k, bit in enumerate(GLYPHS[int(c)]):
                if bit == "1":
                    rect(x + (i * 4 + k % 3)*sx, y + (k//3)*sy, sx, sy, INK)

    rect(axis, bottom-3*pitch, 2, 3*pitch+1, INK)
    for k in range(4):
        y = bottom - k*pitch
        if style == 1:
            rect(axis+6, y, 120, 1, (221, 230, 237))
        if style == 2:
            for x in range(axis+7, 168, 8):
                rect(x, y, 3, 1, (223, 225, 230))
        rect(axis-4, y, 9, 1, INK)
        if visible:
            digits(origin + k*step, axis-28, y-2*sy)
    y = bottom - level*pitch
    rect(124, y-2, 13, 5, BLUE)
    if style != 0:
        rect(128, y-4, 5, 9, BLUE)
    if label is not None:
        digits(label, 157, bottom-2*pitch-2*sy)
    return bytes(canvas)


def read(rgb, layout):
    axis, bottom, pitch, sx, sy, style = layout

    def matches(x, y, color):
        i = 3 * (y * SIDE + x)
        return rgb[i:i+3] == bytes(color)

    def digits(x, y):
        value = ""
        for offset in (0, 4*sx):
            bits = "".join(str(int(matches(x+offset+c*sx, y+r*sy, INK)))
                           for r in range(5) for c in range(3))
            if bits not in GLYPHS:
                if bits != "0"*15 or not value:
                    return None
                break
            value += str(GLYPHS.index(bits))
        return int(value)

    mark_rows = [y for y in range(SIDE) if matches(130, y, BLUE)]
    assert mark_rows
    y = (min(mark_rows) + max(mark_rows)) // 2
    a = digits(axis-28, bottom-3*pitch-2*sy)
    b = digits(axis-28, bottom-2*sy)
    printed = digits(157, bottom-2*pitch-2*sy)
    if a is None or b is None:
        assert a is None and b is None
        return None, printed
    numerator = a*(bottom-y) + b*(y-(bottom-3*pitch))
    value, remainder = divmod(numerator, 3*pitch)
    assert remainder == 0
    return value, printed


def make(out):
    blobs = {}
    stats = {}
    split_hashes = {}
    for split, (count, seed, style) in SPLITS.items():
        rng = random.Random(seed)
        rows, images, family_keys = [], {}, set()
        world = 0
        while world < count:
            # Split-specific renderer, geometry and glyph metrics. No held family can enter train.
            while True:
                layout = (41 + 5*style + rng.randrange(4), 164+4*style+rng.randrange(5),
                          30+2*style+rng.randrange(3), 2+style%2, 2+int(style == 2), style)
                origin, step = rng.randrange(9), rng.randrange(2, 8)
                layout_key = (layout, origin, step)
                if layout_key not in family_keys:
                    family_keys.add(layout_key)
                    break
            family = f"{split}-{world:03}"
            value = origin+2*step
            cases = {"base": (origin, step, 2, value, True),
                     "scale": (origin, step+1, 2, value, True),
                     "origin": (origin+1, step, 2, value, True),
                     "mark": (origin, step, 1, value, True),
                     "label": (origin, step, 2, value+1, True),
                     "hidden": (origin, step, 2, value, False),
                     "alias": (origin+1, step+1, 2, value, False)}
            pictures, truth, family_images = {}, {}, {}
            for variant, args in cases.items():
                raw = render(layout, *args)
                encoded = png(raw)
                decoded = unpack(encoded)
                assert decoded == raw
                truth[variant] = read(decoded, layout)
                a, b, k, label, visible = args
                assert truth[variant] == (a+k*b if visible else None, label)
                name = f"images/{sha(decoded)[:24]}.png"
                family_images[name] = encoded
                pictures[variant] = name
            if images.keys() & family_images.keys():
                continue
            images.update(family_images)
            world += 1
            assert pictures["hidden"] == pictures["alias"]
            assert all(pictures["base"] != pictures[v] for v in ("scale", "origin", "mark", "label"))
            for pair, items, target, differs in (
                    ("scale", ("base", "scale"), "axis", True),
                    ("origin", ("base", "origin"), "axis", True),
                    ("mark", ("base", "mark"), "axis", True),
                    ("ignore_print", ("base", "label"), "axis", False),
                    ("read_print", ("base", "label"), "print", True),
                    ("ambiguous", ("hidden", "alias"), "axis", False)):
                col = int(target == "print")
                assert (truth[items[0]][col] != truth[items[1]][col]) == differs
                for lang, question in zip(("en", "uk"), PROMPTS[target], strict=True):
                    for arm, variant in enumerate(items):
                        answer = truth[variant][col]
                        rows.append(dict(id=f"{family}-{pair}-{lang}-{arm}", group_id=family,
                                         pair_id=f"{family}-{pair}-{lang}", split=split,
                                         task=pair, language=lang, question=question,
                                         image=pictures[variant],
                                         answer=str(answer) if answer is not None else
                                         ("unknown" if lang == "en" else "невідомо")))
        split_hashes[split] = set(images)
        stats[split] = dict(families=count, rows=len(rows), images=len(images))
        blobs[f"{split}/rows.jsonl"] = "".join(map(line, rows)).encode()
        blobs.update({f"{split}/{p}": b for p, b in images.items()})
    for a, b in (("train", "dev"), ("train", "held"), ("dev", "held")):
        assert not split_hashes[a] & split_hashes[b]
    blobs["manifest.json"] = line({"schema": "axis-chart-qa-v1", "license": "CC0-1.0",
                                    "counts": stats, "sha256": {k: sha(v) for k, v in blobs.items()}}).encode()
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(blobs.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 30, 0, 0, 0))
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    print(line(stats), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    make(parser.parse_args().archive)
