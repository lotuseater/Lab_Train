# Local data-prep (not part of the repo): a balanced sample of Perception Test videos (CC BY 4.0) as 16 frames each
# plus question rows, for Lab_Train. Usage: derive.py OUT_DIR N_PER_AREA [SPLIT=valid|train]
import bz2, hashlib, json, os, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(__file__))
import zip_range
out, per_area = sys.argv[1], int(sys.argv[2])
split = sys.argv[3] if len(sys.argv) > 3 else "valid"
URL = f"https://storage.googleapis.com/dm-perception-test/zip_data/{split}_videos.zip"
ann = json.loads(zipfile.ZipFile(f"/tmp/pt/{split}_annotations.zip").read(f"all_{split}.json"))
cut = json.load(open(f"/tmp/pt/cut_frame_mapping_{split}.json"))
if not os.path.exists(f"/tmp/pt/{split}_index.json"):
    json.dump(zip_range.central(URL), open(f"/tmp/pt/{split}_index.json", "w"))
index = json.load(open(f"/tmp/pt/{split}_index.json"))
def key(v): return hashlib.sha256(("lab-train-20261223:" + v).encode()).hexdigest()
chosen, used = {}, set()
for area in ["memory", "abstraction", "physics", "semantics"]:
    cands = sorted((v for v, a in ann.items() if a.get("action_localisation") and any(q["area"] == area for q in a.get("mc_question", []))), key=key)
    n = 0
    for v in cands:
        if v in used: continue
        chosen[v] = area; used.add(v); n += 1
        if n == per_area: break
os.makedirs(f"{out}/frames", exist_ok=True)
rows, videos = [], []
K = 16
for v, area in chosen.items():
    a = ann[v]; meta = a["metadata"]
    nf = int(meta["num_frames"]); c = cut.get(v, -1); end = int(c) if isinstance(c, (int, float)) and c > 0 else nf
    end = max(K, min(end, nf))
    mp4 = f"/tmp/pt/{v}.mp4"
    entry = index[f"videos/{v}.mp4"]
    method, csize, usize, off = entry
    if method == 12:
        h = zip_range.rng(URL, off, off + 29)
        import struct
        nlen, xlen = struct.unpack("<HH", h[26:30])
        data = bz2.decompress(zip_range.rng(URL, off + 30 + nlen + xlen, off + 30 + nlen + xlen + csize - 1))
        assert len(data) == usize
        open(mp4, "wb").write(data)
    else:
        zip_range.extract(URL, entry, mp4)
    picks = [int((2 * i + 1) * end / (2 * K)) for i in range(K)]
    fr = float(meta["frame_rate"])
    names = []
    for i, f in enumerate(picks):
        name = f"frames/{v}_{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{f / fr:.4f}", "-i", mp4, "-frames:v", "1",
                        "-vf", "scale='if(gt(iw,ih),336,-2)':'if(gt(iw,ih),-2,336)'", "-q:v", "4", f"{out}/{name}"], check=True)
        names.append(name)
    os.remove(mp4)
    videos.append({"video": v, "area": area, "frames": names, "frame_ids": picks, "frame_rate": fr, "num_frames": nf, "used_until": end})
    for q in a.get("mc_question", []):
        rows.append({"id": f"pt-{v}-mc{q['id']}", "video": v, "task": "mc_question", "question": q["question"], "options": q["options"],
                     "answer_id": q["answer_id"], "area": q["area"], "reasoning": q["reasoning"], "tags": q.get("tag", [])})
    labels = [s["label"] for s in a.get("action_localisation", [])]
    for s in a.get("action_localisation", []):
        f0, f1 = s["frame_ids"]
        if labels.count(s["label"]) != 1 or f1 >= end or (f1 - f0) > end / 3: continue
        mid = (f0 + f1) / 2
        third = ["beginning", "middle", "end"][min(2, int(3 * mid / end))]
        evidence = [i for i, f in enumerate(picks) if f0 <= f <= f1]
        rows.append({"id": f"pt-{v}-al{s['id']}", "video": v, "task": "action_when", "action": s["label"],
                     "question": f"When does this happen in the video: {s['label'][0].lower() + s['label'][1:]}? Answer beginning, middle or end.",
                     "answer": third, "frame_span": [f0, f1], "evidence_frames": evidence})
    print(v, area, len(rows), flush=True)
json.dump(videos, open(f"{out}/videos.json", "w"), indent=1)
with open(f"{out}/rows.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
