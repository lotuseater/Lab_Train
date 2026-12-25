#!/usr/bin/env python3
"""Perception Test object tracks -> one TSV row per box (local data prep, not Lab code).
Usage: derive_tracks.py all_train.json OUT.tsv [--videos N] [--salt S]
Videos are picked in the order of sha256(salt + video id); boxes keep the source's normalised [x1,y1,x2,y2]."""
import hashlib, json, sys
src, out = sys.argv[1], sys.argv[2]
n = None; salt = "lab-train-20261224:"
a = sys.argv[3:]
for i in range(0, len(a), 2):
    if a[i] == "--videos": n = int(a[i + 1])
    elif a[i] == "--salt": salt = a[i + 1]
d = json.load(open(src))
ids = sorted(d, key=lambda v: hashlib.sha256((salt + v).encode()).hexdigest())
if n: ids = ids[:n]
rows = 0
with open(out, "w") as f:
    f.write("video\ttrack\tlabel\tcamera_moving\tcup_game\toccluder\twidth\theight\tt_ms\tcx\tcy\tw\th\tmasked\n")
    for v in sorted(ids):
        m = d[v]["metadata"]; H, W = m["resolution"]
        for o in d[v]["object_tracking"]:
            for (x1, y1, x2, y2), ts, mk in zip(o["bounding_boxes"], o["timestamps"], o["is_masked"]):
                f.write(f"{v}\t{o['id']}\t{o['label'].replace(chr(9),' ')}\t{m['is_camera_moving']}\t{m['is_cup_game']}\t{o['is_occluder']}\t{W}\t{H}\t{ts//1000}\t"
                        f"{(x1+x2)/2:.4f}\t{(y1+y2)/2:.4f}\t{x2-x1:.4f}\t{y2-y1:.4f}\t{mk}\n")
                rows += 1
print(len(ids), "videos,", rows, "boxes")
