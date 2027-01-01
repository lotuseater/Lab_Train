"""End-to-end synthetic Native responses. No model, training or network."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path("candidates/real-photo-point-authority-v2/data")
manifest = (root / "MANIFEST.json").read_bytes()
files = json.loads(manifest)["files"]


def rows(name):
    return [json.loads(line) for line in (root / name).read_text().splitlines()]


identity = {"grid": 48, "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
            "held_inputs_sha256": files["held/inputs.jsonl"], "held_targets_sha256": files["held/targets.jsonl"]}
photos = {r["image"]: r for r in rows("sources.jsonl")}
answers = {r["id"]: r["answer"] for r in rows("held/targets.jsonl")}
normal = []
for row in rows("held/inputs.jsonl"):
    photo = photos[row["image"]]
    frame = {"sha256": photo["image_sha256"], "size": photo["size"], "source_anchor": row["anchor"]}
    normal.append({"id": row["id"], "image_frame": frame, "stop": "eos", "text": json.dumps(answers[row["id"]])})
none = [dict(r, stop="length") for r in normal]
report = {"picture_stream": {"open_identity": identity}, "picture_open_rows": {"normal": normal, "none": none}}
script = Path(__file__).with_name("compare-native-point-outlines.py")


def score(adaptive, export=False):
    with TemporaryDirectory() as directory:
        src, dst = Path(directory) / "input.json", Path(directory) / "output.json"
        src.write_text(json.dumps(report))
        cmd = [sys.executable, str(script), "--held", str(root / "held"), "--native-result", str(src), "--out", str(dst)]
        if adaptive:
            cmd.extend(["--adaptive-refiner", sys.argv[1]])
        if export:
            cmd.extend(["--edits-dir", str(Path(directory) / "edits")])
        subprocess.run(cmd, check=True)
        return json.loads(dst.read_text())


baseline = score(False)
trial = score(True, True)
assert trial["all"]["raw"] == baseline["all"]["raw"]
assert abs(baseline["all"]["refined"]["meanIoU"] - .8834340576797448) < 1e-10
assert abs(trial["all"]["refined"]["meanIoU"] - .9134811690024429) < 1e-10
assert abs(trial["all"]["refined"]["meanBoundaryF1At3px"] - .9021150858026757) < 1e-10
assert trial["all"]["none"]["incomplete"] == 70
assert trial["all"]["refined"]["backgroundCorrect"] == 14
assert trial["all"]["refined"]["positiveAnchorHits"] == 56
assert trial["all"]["refined"]["bothCorrect"] == 28
assert len(trial["edits"]) == 56
print(json.dumps(trial["all"]["refined"], sort_keys=True))
# An outlined mask missing the point is scored unchanged but must not produce an edit.
normal[0]["text"] = json.dumps({"status": "outlined", "runs": [0, 1, 2303]})
for r in normal[1:]:
    r["stop"] = "length"
miss = score(True, True)
assert miss["all"]["refined"]["incomplete"] == 69
assert miss["rows"][0]["refinement"]["reason"] == "raw_anchor_miss"
assert miss["rows"][0]["raw"] == miss["rows"][0]["refined"]
assert not miss["edits"]
