#!/usr/bin/env python3
"""Adds to each question row the sample frame of each second it looks at (local data prep, not Lab code).
Usage: add_frame_paths.py boxes.jsonl questions.jsonl OUT.jsonl; rows whose seconds have no frame are dropped
(with their twins)."""
import json, sys
frames = {}
for line in open(sys.argv[1]):
    r = json.loads(line)
    frames.setdefault((r["video"], int(round(r["t"]))), r["path"])
rows = [json.loads(l) for l in open(sys.argv[2])]
keep = [all((r["video"], s) in frames for s in r["seconds"]) for r in rows]
for i, r in enumerate(rows):   # a pair stays whole
    if r.get("twin_offset", 0) and not keep[i + r["twin_offset"]]: keep[i] = False
n = 0
with open(sys.argv[3], "w") as out:
    for r, k in zip(rows, keep):
        if not k: continue
        r["frames"] = [frames[(r["video"], s)] for s in r["seconds"]]
        out.write(json.dumps(r) + "\n"); n += 1
print(n, "rows of", len(rows))
