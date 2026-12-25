#!/usr/bin/env python3
"""boxes.jsonl (sample_boxes.py) -> the track TSV that build_vision_track_questions reads, one row per box at the
sample frame's time (local data prep, not Lab code). Usage: boxes_tsv.py boxes.jsonl OUT.tsv"""
import json, sys
with open(sys.argv[2], "w") as out:
    out.write("video\ttrack\tlabel\tcamera_moving\tcup_game\toccluder\twidth\theight\tt_ms\tcx\tcy\tw\th\tmasked\n")
    for line in open(sys.argv[1]):
        r = json.loads(line)
        t = int(round(r["t"] * 1000))
        for o in r["objects"]:
            out.write(f"{r['video']}\t{o['track']}\t{o['label']}\t0\t0\t0\t0\t0\t{t}\t{o['x']}\t{o['y']}\t{o['w']}\t{o['h']}\t0\n")
