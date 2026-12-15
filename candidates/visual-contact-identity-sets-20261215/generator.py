#!/usr/bin/env python3
"""Build a set-valued training candidate for same-colour contact identity."""
from __future__ import annotations

import argparse
import base64
from collections import deque
import hashlib
import json
from pathlib import Path
import zlib


WIDTH = HEIGHT = 32
FRAMES = 18
CONTACTS = (1, 3, 5, 7)
PHASES = (-2, -1, 0, 1, 2)
PLACEMENTS = 8
LABELS = ("bounce", "pass")


def disk(cx, cy, radius):
    return {(x, y) for y in range(max(0, cy-radius), min(HEIGHT, cy+radius+1))
            for x in range(max(0, cx-radius), min(WIDTH, cx+radius+1))
            if (x-cx)**2 + (y-cy)**2 <= radius**2}


def components(points):
    left, out = set(points), []
    while left:
        seed = left.pop()
        part, queue = {seed}, deque([seed])
        while queue:
            x, y = queue.popleft()
            for point in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if point in left:
                    left.remove(point)
                    part.add(point)
                    queue.append(point)
        out.append(part)
    return sorted(out, key=lambda part: sum(x for x, _ in part) / len(part))


def render(contact, phase, placement, label, cue):
    if (contact not in CONTACTS or phase not in PHASES
            or placement not in range(PLACEMENTS) or label not in LABELS
            or cue not in ("symmetric", "size")):
        raise ValueError("unregistered selector")
    radius_a, radius_b = (2, 2) if cue == "symmetric" else (2, 3)
    before = (FRAMES-contact)//2
    center, center_y = 16+phase, 8+2*placement
    separation = radius_a+radius_b+2
    frames = []
    for tick in range(FRAMES):
        if tick < before:
            distance = separation + (before-1-tick)//2
            ax, bx = center-distance, center+distance
        elif tick < before+contact:
            ax = bx = center
        else:
            distance = separation + (tick-before-contact)//2
            ax, bx = ((center+distance, center-distance) if label == "pass"
                      else (center-distance, center+distance))
        frames.append(disk(ax, center_y, radius_a) | disk(bx, center_y, radius_b))
    return frames


def raw_pixels(frames):
    return bytes((x, y) in frame for frame in frames
                 for y in range(HEIGHT) for x in range(WIDTH))


def encode(frames):
    raw = raw_pixels(frames)
    return (base64.b64encode(zlib.compress(raw, 9)).decode(),
            hashlib.sha256(raw).hexdigest())


def decode(value):
    raw = zlib.decompress(base64.b64decode(value, validate=True))
    if len(raw) != FRAMES*HEIGHT*WIDTH or any(byte not in (0, 1) for byte in raw):
        raise ValueError("invalid pixel payload")
    return raw


def build():
    rows, pixels = [], set()
    for contact in CONTACTS:
        for phase in PHASES:
            for placement in range(PLACEMENTS):
                program = f"c{contact}-p{phase:+d}-y{placement}"
                symmetric = {label: render(contact, phase, placement, label, "symmetric")
                             for label in LABELS}
                if raw_pixels(symmetric["bounce"]) != raw_pixels(symmetric["pass"]):
                    raise ValueError("symmetric counterfactual became identifiable")
                variants = [("symmetric", "set", symmetric["bounce"], list(LABELS))]
                cued = {label: render(contact, phase, placement, label, "size")
                        for label in LABELS}
                if raw_pixels(cued["bounce"]) == raw_pixels(cued["pass"]):
                    raise ValueError("size cue did not change pixels")
                variants += [("size", label, cued[label], [label]) for label in LABELS]
                for cue, variant, frames, answers in variants:
                    payload, digest = encode(frames)
                    if digest in pixels:
                        raise ValueError("duplicate pixel sequence")
                    pixels.add(digest)
                    counts = [len(components(frame)) for frame in frames]
                    if counts.count(1) != contact or counts[0] != 2 or counts[-1] != 2:
                        raise ValueError("contact structure changed")
                    rows.append({
                        "schema": "visual-contact-set-v1",
                        "id": f"{program}-{cue}-{variant}",
                        "group": program,
                        "input": {
                            "shape_tyx": [FRAMES, HEIGHT, WIDTH],
                            "dtype": "uint8_binary",
                            "encoding": "zlib_base64_row_major",
                            "pixels": payload,
                        },
                        "target": {"acceptable_identity_transitions": answers},
                        "audit": {
                            "pixel_sha256": digest,
                            "cue_family": cue,
                            "contact_frames": contact,
                            "phase": phase,
                            "placement": placement,
                            "latent_variant": variant,
                        },
                    })
    if len(rows) != 480:
        raise ValueError("wrong candidate size")
    return rows


def serialized():
    return b"".join((json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode()
                    for row in build())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = serialized()
    if args.write:
        Path("train.jsonl").write_bytes(data)
    print(len(build()), len(data), hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
