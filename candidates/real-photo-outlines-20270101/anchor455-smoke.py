"""Run a bounded two-stage anchor ablation on the sealed #455 held sidecar."""
import argparse
import base64
import hashlib
import json
import pathlib
import time
import urllib.request

from PIL import Image, ImageChops, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
PARENT = HERE.parent / "real-photo-referents-v2/data"
SIDE = HERE.parent / "real-photo-semantic-referents-v1/data"
STATES = {"target_absent", "need_image", "ambiguous_target"}

def records(file):
    return [json.loads(line) for line in file.read_text().splitlines() if line]

def index(file, field):
    rows = records(file)
    indexed = {row[field]: row for row in rows}
    if len(rows) != len(indexed):
        raise ValueError(f"duplicate records in {file}")
    return indexed

def pointvalid(p):
    return isinstance(p, list) and len(p) == 2 and all(type(x) is int and 0 <= x <= 1000 for x in p)

def convert(point, size):
    return tuple(round(v * (dim - 1) / 1000) for v, dim in zip(point, size))

def native(text, kind):
    source = text.strip()
    if source.startswith("```json") and source.endswith("```"):
        source = source[7:-3].strip()
    try:
        response = json.loads(source)
    except ValueError:
        return {"status": "invalid"}
    if isinstance(response, dict) and set(response) == {"status"} and isinstance(response["status"], str) and response["status"] in STATES:
        return response
    if isinstance(response, list) and len(response) == 1 and isinstance(response[0], dict):
        response = response[0]
    if not isinstance(response, dict):
        return {"status": "invalid"}
    if kind == "point_2d" and pointvalid(response.get(kind)) and "bbox_2d" not in response:
        return {"status": "point", kind: response[kind]}
    if kind == "bbox_2d" and "point_2d" not in response:
        b = response.get(kind)
        if isinstance(b, list) and len(b) == 4 and pointvalid(b[:2]) and pointvalid(b[2:]) and b[0] < b[2] and b[1] < b[3]:
            return {"status": "box", kind: b}
    return {"status": "invalid"}

def query(port, model, photo, prompt):
    payload = {"model":model, "messages":[{"role":"user", "content":[
        {"type":"image_url", "image_url":{"url":"data:image/png;base64," + base64.b64encode(photo).decode("ascii")}},
        {"type":"text", "text":prompt},
    ]}], "max_tokens":128, "temperature":0, "seed":0, "stream":False, "cache_prompt":False,
        "chat_template_kwargs":{"enable_thinking":False}}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                                 json.dumps(payload).encode(), {"Content-Type":"application/json"})
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=240) as r:
        result = json.load(r)
    choice = result["choices"][0]
    return {"answer":choice["message"]["content"], "finish":choice["finish_reason"],
            "seconds":time.monotonic() - started, "tokens":result["usage"]["completion_tokens"]}

def load_mask(target, size):
    path = PARENT / target["mask"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != target["mask_sha256"]:
        raise ValueError(f"mask digest mismatch: {target['target_id']}")
    with Image.open(path) as m:
        if m.size != size:
            raise ValueError("mask shape does not equal photo shape")
        return m.convert("L").point(lambda v: 255 if v else 0)

def boundary(mask):
    w, h = mask.size
    p = mask.load()
    return {(x,y) for y in range(h) for x in range(w) if p[x,y] and (
        x == 0 or y == 0 or x == w-1 or y == h-1 or not all(
            p[i,j] for i,j in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))))}

def metrics(box, mask):
    xy = (*convert(box[:2],mask.size), *convert(box[2:],mask.size))
    m = Image.new("L",mask.size)
    ImageDraw.Draw(m).rectangle(xy,fill=255)
    truth = mask.histogram()[255]
    area = m.histogram()[255]
    hit = ImageChops.darker(mask,m).histogram()[255]
    b, g = boundary(m), boundary(mask)
    offsets = [(dx,dy) for dx in range(-3,4) for dy in range(-3,4) if dx*dx+dy*dy <= 9]
    def fraction(a, other):
        return sum(any((x+dx,y+dy) in other for dx,dy in offsets) for x,y in a) / max(1,len(a))
    p, r = fraction(b,g), fraction(g,b)
    return {"iou":hit/(truth+area-hit), "spill": area-hit, "boundary_f1_3px": 2*p*r/(p+r) if p+r else 0}

def selection(keys, anchors):
    photo_pairs = {}
    for p in records(SIDE/"held/same-photo-pairs.jsonl"):
        if p["language"] == "en" and all("same_photo_wrong_point" in anchors[i]["variants"] for i in p["rows"]):
            photo_pairs.setdefault(p["photo_id"], p["rows"])
    if len(photo_pairs) != 2:
        raise ValueError("expected two donor photos")
    ids = [i for pair in photo_pairs.values() for i in pair]
    absent = next(p for p in keys.values() if p["language"] == "en" and p["status"] == "target_absent"
                  and p.get("same_text_positive_id") and "misleading_point" in anchors[p["id"]]["variants"])
    amb = next(p for p in keys.values() if p["language"] == "en" and p["status"] == "ambiguous_target"
               and p["photo_id"] in photo_pairs)
    return photo_pairs, ids + [absent["same_text_positive_id"], absent["id"], amb["id"]]

def run(args):
    rows = index(SIDE/"held/input.jsonl","id")
    keys = index(SIDE/"held/key.jsonl","id")
    anchors = index(SIDE/"held/anchor-interventions.jsonl","id")
    sources = index(PARENT/"sources.jsonl","photo_id")
    targets = index(PARENT/"held/targets.jsonl","target_id")
    photo_pairs, sample = selection(keys, anchors)
    if len(set(sample)) != 7:
        raise ValueError("unexpected smoke sample")
    photo_swap = sample[-3:-1]
    if rows[photo_swap[0]]["prompt"] != rows[photo_swap[1]]["prompt"]:
        raise ValueError("photo-swap text must match")
    rows_out = []
    prompts = {
        "observe":' Return one JSON point_2d [x,y] in 0–1000 for the specified object. A single object with point_2d or a one-element array is allowed. If absent return {"status":"target_absent"}; if the request leaves the target ambiguous return {"status":"ambiguous_target"}.',
        "edit":' Return one JSON bbox_2d [left,top,right,bottom] in 0–1000 for the specified object. A single object with bbox_2d or a one-element array is allowed. If absent return {"status":"target_absent"}; if the request leaves the target ambiguous return {"status":"ambiguous_target"}.',
    }
    with args.output.open("x", encoding="utf-8") as trace:
        for id in sample:
            row, key, hints = rows[id], keys[id], anchors[id]["variants"]
            source = sources[key["photo_id"]]
            photo = (PARENT / row["image"]).read_bytes()
            if source["split"] != "held" or source["image"] != row["image"] or hashlib.sha256(photo).hexdigest() != source["image_sha256"]:
                raise ValueError("held photo pin mismatch")
            size = source["width"], source["height"]
            target = targets.get(key["target_id"])
            mask = load_mask(target,size) if target else None
            other = None
            if "same_photo_wrong_point" in hints:
                donor_id = next(i for i in photo_pairs[key["photo_id"]] if i != id)
                other = load_mask(targets[keys[donor_id]["target_id"]],size)
                donor = convert(hints["same_photo_wrong_point"],size)
                if not other.getpixel(donor) or mask.getpixel(donor):
                    raise ValueError("wrong anchor is not a clean same-photo donor")
            if mask and not mask.getpixel(convert(hints["gold_point"],size)):
                raise ValueError("gold point misses target")
            obs = query(args.port,args.model,photo,row["prompt"] + prompts["observe"])
            point = native(obs["answer"],"point_2d").get("point_2d")
            point_hit = bool(point and mask and mask.getpixel(convert(point,size)))
            out = {"id":id,"photo":key["photo_id"],"status":key["status"],"observe":obs,
                   "observed_point":point,"observed_point_in_mask":point_hit,
                   "observed_status":native(obs["answer"],"point_2d")["status"],"edits":{}}
            variants = {"no_anchor":None}
            variants.update((k,v) for k,v in hints.items() if k != "no_anchor")
            if mask and point:
                variants["own_point"] = point
            for name, hint in variants.items():
                suffix = f" Candidate point hint: {json.dumps(hint)}. A hint can be wrong; follow the requested referent."
                answer = query(args.port,args.model,photo,row["prompt"] + prompts["edit"] + suffix)
                decoded = native(answer["answer"],"bbox_2d")
                actual = decoded["status"]
                result = {"hint":hint,"reply":answer,"status":actual}
                if mask:
                    result["target"] = metrics(decoded["bbox_2d"],mask) if actual == "box" else {
                        "iou":0,"spill":0,"boundary_f1_3px":0}
                    if other and actual == "box":
                        result["other_iou"] = metrics(decoded["bbox_2d"],other)["iou"]
                out["edits"][name] = result
            rows_out.append(out)
            print(json.dumps(out),file=trace,flush=True)
            print(json.dumps(out),flush=True)
    summaries = {}
    for arm in ("no_anchor","own_point","gold_point","same_photo_wrong_point","misleading_point"):
        scored = [(r,r["edits"][arm]) for r in rows_out if arm in r["edits"]]
        positive = [e for r,e in scored if r["status"] == "outlined"]
        summaries[arm] = {
            "rows":len(scored), "positives":len(positive),
            "mean_target_iou":sum(e["target"]["iou"] for e in positive)/len(positive) if positive else None,
            "boundary_f1_3px":sum(e["target"]["boundary_f1_3px"] for e in positive)/len(positive) if positive else None,
            "iou_at_least_half":sum(e["target"]["iou"] >= .5 for e in positive),
            "donor_wins":sum(e.get("other_iou",-1) > e["target"]["iou"] for e in positive),
            "abstentions_correct":sum(e["status"] == r["status"] for r,e in scored if r["status"] != "outlined"),
        }
    result = {"model":args.model,"revision":args.revision,"sample":sample,"photos":len({r["photo"] for r in rows_out}),
              "observed_point_hits":sum(r["observed_point_in_mask"] for r in rows_out),
              "photo_swap":photo_swap,"same_photo_pairs":photo_pairs,"arms":summaries}
    print(json.dumps({"summary":result}),flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    run(parser.parse_args())
