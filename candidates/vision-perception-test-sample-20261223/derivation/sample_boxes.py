#!/usr/bin/env python3
"""Boxes of the annotated objects at the sample's frames (local data prep, not Lab code).
Usage: sample_boxes.py videos.json tracks.tsv OUT.jsonl
For each video of videos.json and each of its frames (frame_ids / fps = time), each track's box is interpolated
linearly between its two annotated timestamps around that time, when both lie within 1.1 s of it and neither is
masked; person, body-part and worn-clothing labels are left out (the rule of labnn::vision_track_questions)."""
import json, sys, bisect, collections
FIRST = {"person", "persons", "people", "human"}
LAST = {"person","people","human","man","woman","men","women","boy","girl","child","children","kid","kids","baby","hand","hands",
        "finger","fingers","thumb","arm","arms","leg","legs","foot","feet","head","face","hair","body","palm","wrist","elbow","knee"}
WORN_LAST = {"tshirt","t-shirt","shirt","pants","trousers","jeans","shorts","dress","skirt","hoodie","sweater","jumper",
             "sweatshirt","jacket","coat","blouse","vest","sock","socks","shoe","shoes","sneaker","sneakers","boot","boots",
             "sandal","sandals","slipper","slippers","glove","gloves","scarf","glasses","sunglasses","spectacles","uniform",
             "pyjamas","pajamas","leggings","tights","kurta","saree","sari"}
WORN_WHOLE = {"cap","hat","beanie","watch","wristwatch","wrist-watch","headband","bracelet","necklace","earring","earrings",
              "ring","mask","face-mask"}
def is_person(l):   # labnn::vision_track_questions::is_off_limits_label: a person, a body part, or what may be worn
    whole = l.lower().replace("_", "-").replace(" ", "-")
    w = whole.split("-")
    return w[0] in FIRST or w[-1] in LAST or whole in WORN_WHOLE or whole in WORN_LAST or w[-1] in WORN_LAST
videos = json.load(open(sys.argv[1]))
want = {v["video"] for v in videos}
tracks = collections.defaultdict(lambda: collections.defaultdict(list))   # video -> (track,label) -> [(t, cx, cy, w, h)]
with open(sys.argv[2]) as f:
    next(f)
    for line in f:
        c = line.rstrip("\n").split("\t")
        if c[0] not in want or c[13] == "1" or is_person(c[2]): continue
        tracks[c[0]][(int(c[1]), c[2])].append((int(c[8]) / 1000.0, float(c[9]), float(c[10]), float(c[11]), float(c[12])))
n_boxes = 0
with open(sys.argv[3], "w") as out:
    for v in videos:
        fps = v.get("fps") or v.get("frame_rate")
        for k, (fid, path) in enumerate(zip(v["frame_ids"], v["frames"])):
            t = fid / fps
            objs = []
            for (tid, label), pts in tracks[v["video"]].items():
                pts.sort()
                ts = [p[0] for p in pts]
                i = bisect.bisect_left(ts, t)
                if i < len(pts) and abs(ts[i] - t) < 1e-6: a = b = pts[i]
                elif 0 < i < len(pts): a, b = pts[i - 1], pts[i]
                else: continue
                if t - a[0] > 1.1 or b[0] - t > 1.1: continue
                u = 0.0 if b[0] == a[0] else (t - a[0]) / (b[0] - a[0])
                box = [round(a[j] + u * (b[j] - a[j]), 4) for j in range(1, 5)]
                objs.append({"track": tid, "label": label, "x": box[0], "y": box[1], "w": box[2], "h": box[3]})
            n_boxes += len(objs)
            out.write(json.dumps({"video": v["video"], "frame": k, "path": path, "t": round(t, 3), "objects": objs}) + "\n")
print(len(videos), "videos,", n_boxes, "boxes")
